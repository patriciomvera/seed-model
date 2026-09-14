Task: Seed Model v0.3 — first bounded associative memory within innate priorities

Work directly on main. Follow AGENTS.md. Keep task instructions, implementation, documentation, tests, runtime messages, and commits in English. Preserve unrelated changes and frozen historical code, contracts, and results.

The reviewed checkpoint is 404ff50f4eef8903886f0acab988acdc316187c9. Use the current checkout as the source of truth and inspect subsequent changes rather than resetting to this checkpoint.

Objective

Implement one small acquired-memory candidate and its matched memory-disabled controller on the existing S0 static-foraging foundation. Verify acquisition, bounded retention, updating/forgetting, and a permitted effect on action selection. Keep scientific utility and survival comparisons for a later task.

The governing decision is: innate needs and priorities remain stable; experience can change a declared choice within those priorities. Memory does not rewrite the survival objective or override the innate mode hierarchy in this first implementation. Food preferences must arise from permitted experience, not from food labels or researcher-assigned rankings.

Complete the implementation and engineering checks in this task; do not stop after writing another design document.

1. Reconcile the current contract before implementing it

Read the applicable instructions and these current sources:

- docs/v0_3/README.md.
- docs/v0_3/EXPERIENCE_MEMORY_DECISION_CONTRACT.md.
- docs/v0_3/SCENARIO_COMPARISON_PLAN.md.
- docs/INSTINCT.md and the v0.3 reuse inventory.
- v0_3/seed_model/instinct.py, lifecycle.py, static_foraging.py, and the relevant existing tests and READMEs.

Update the experience contract to incorporate the decisions below. Correct stale present-tense claims: S0 food visibility, finite energy gains, consumption, reappearance, and the integrated loop already exist. Replace the obsolete next-step section and reconcile the earlier unrestricted-selector proposal with the newly agreed authority boundary. Preserve historical explanations as historical explanations.

Keep V03-H1–H4 provisional and canonical in their existing document. This task operationalizes a first mechanism, not a scientific protocol or a conclusion about those hypotheses.

2. Define one narrow decision opening

Implement a separately identified controller variant around the existing ROM. Preserve the unchanged ROM reference and its existing authority checks. Do not impersonate a ROM-only decision when memory changes the action.

For this first candidate, memory may only rank currently visible compact surface candidates while the ROM is in approach mode:

- Avoid: execute the inherited avoidance decision unchanged.
- Approach: enumerate compact candidates using the existing local ray segmentation. Memory may select a different visible compact candidate. Generate its turn and forward command using the inherited directed-approach rule and motor support.
- Persist and explore: execute the inherited decisions unchanged.

The highest-priority mode remains the mode chosen by the ROM. Negative learned estimates cannot veto that mode, disable feeding, or create an idle action. If all visible candidates have unfavorable estimates, choose within the same permitted approach choices.

For approach, rank candidates by the learned association score described below. Use zero as the declared neutral score for an unknown or expired association. Break score ties using the inherited nearest-compact selection and its stable tie order. Do not add a food-quality bonus, scarcity bonus, new exploration schedule, or hardcoded preference for any geometry.

With no effective memory evidence, reproduce the ROM's action, mode, next working state, and RNG consumption exactly. Preserve continuous random-walk exploration; do not quantize it as a side effect of adding a memory candidate.

If memory selects another approach candidate, update the bounded pursuit trace consistently with that selected candidate and the issued turn. Do not retain the trace of a rejected ROM target, freeze working state, or advance it twice. Issued rotation is permitted; realized displacement remains unavailable to the controller.

This is deliberately a first visible-candidate selection mechanism. It does not learn global places, routes, out-of-sight search, rejection of every visible cue, or when to abandon the approach mode. Document these limits rather than claiming complete food recognition or navigation.

3. Implement bounded contextual outcome associations

Use a small tabular associative mechanism with a hard capacity and a finite eligibility trace. No neural network, pretrained encoder, replay training, optimizer, episodic store, or general agent framework is needed.

Each association relates:

- A compact, deterministic representation of the current permitted binocular observation.
- The candidate's local perceptual geometry and proposed approach action.
- The organism's current energy context.
- A learned scalar estimate derived from subsequent experienced energy changes.

Use fixed ordered pooling and quantization of local ray distances, plus declared candidate/action/body fields. Cover both eyes and the full angular field. Fix and document the representation dimensions, binning, distance units, bounds, and key construction before testing. Use fixed organism/configuration constants, never scene-wide normalization, world size, object IDs, global position, or true target distance. Ray-measured local distance is allowed.

Keep this representation deterministic and independent of food yield or encounter outcomes. Query an association using the current candidate and its proposed action; associate learning with the action actually issued. Do not update a rejected alternative as if it had been executed.

Use this explicit first update rule:

- The bodily outcome for transition t is r_t = energy_(t+1) - energy_t.
- Retain selected approach association keys for at most W completed-transition ages, including the current selected key at age zero. Advance ages on every actual transition, including avoid, persist, and explore transitions. Append a new key only for an issued approach action.
- For an eligible key occurrence of age a, use weight lambda^a, with 0 < lambda <= 1. Combine duplicate occurrences by key and normalize over all eligible occurrences to obtain a credit fraction c_k for each distinct key.
- After the transition completes, update each eligible association once: Q_k <- Q_k + alpha * c_k * (r_t - Q_k), where 0 < alpha <= 1. A new association starts at Q_k = 0. If the trace is empty, there is no associative update.

This is a declared engineering rule for distributing a bodily outcome over recent issued choices. It is not a causal attribution to a particular food item, a calibrated food-value estimate, or a demonstrated biological mechanism. It does not reconstruct food yield by adding simulator metabolic accounting to the observed energy delta. Saturation and mixed consumption remain part of the outcome the organism actually experiences.

Implement a hard maximum K of association entries and a maximum W of trace occurrences. Use deterministic eviction based on oldest learning update, with a documented stable tie rule. Add a configurable finite maximum age since learning update; expired associations return the neutral score and are removed. Retrieval alone must not refresh retention. Specify deterministic ordering when expiration, insertion, eviction, duplicate keys, and multiple credited updates coincide.

Contradictory outcomes must be able to revise an existing association. Time-based expiration is a candidate forgetting rule, not a claim that absence proves a remembered relation false.

Expose only the small configuration needed for capacity, representation, learning rate, trace horizon/decay, and retention. Provide one documented engineering configuration. Do not optimize or sweep it, and do not describe it as the best configuration for S0.

Account for keys, values, update metadata, eligibility traces, and any indexes or pending experience. No unbounded history, hidden replay collection, or unbounded deduplication set may accumulate. Separate logical storage from runtime/container overhead. Report query/update counts and retained storage; do not convert them into simulated bodily energy in this task.

Keep the decision boundary usable by a later memory candidate without requiring that candidate to share this tabular storage or representation. A small shared scoring boundary and a neutral implementation are sufficient; avoid speculative abstractions.

4. Integrate through the actual S0 transition

Give controller and memory functions only explicit allowed inputs: local ray observations, own energy/hunger, issued actions, and completed bodily consequences. The controller may own ROM working state and RNG. The memory must not receive simulator containers or observer records and then attempt to filter them internally.

Global pose, food identity, food yield, availability flags, reappearance schedules, simulator step indexes, contact labels, effective actions, realized displacement, and researcher accounting remain forbidden memory inputs. The memory may maintain its own bounded ages from the number of completed organism transitions.

Address these existing integration details explicitly:

- static_foraging.transition currently activates due food before constructing the observation used by the ROM. A memory controller must receive that same prepared observation. Do not choose an external action from observe(state) and then activate food inside transition afterward.
- The externally supplied action path currently leaves ROM working state unchanged. Do not use it as the integrated memory-controller path without correctly carrying the selected decision's next working state.

Refactor only the necessary preparation/decision/resolution boundary. Keep one canonical next ROM working state and one state advance per step. Preserve existing ROM-only and explicit-action engineering behavior, with regression checks for any intentional API adaptation.

The executable sequence must be:

1. Apply due environment activation and construct the current allowed observation.
2. Evaluate the ROM and retrieve only previously acquired memory.
3. Select and issue one permitted action.
4. Resolve motion, contact, consumption, metabolism, energy clamping, and exhaustion through S0.
5. Obtain the completed bodily consequence and next observation.
6. Update the bounded memory exactly once from that completed experience.

The current outcome must never influence the action that produced it. The observation after resolution and the next step's observation after any new activation are distinct phases; document them accurately.

Feeding preserves the lifetime, memory, and appropriate working state. Birth resets associations, trace, retention ages, and counters and supplies independently owned RNG/state. Updating one lifetime must not mutate another. Complete the final permitted update after a terminal transition, but never issue another action from an exhausted lifetime. Re-reading observations or diagnostics must not train memory again.

Observer diagnostics may record the ROM proposal, final action, selection source, candidate scores, and a compact description of the applied update. These outputs must never be fed back as privileged controller inputs. Do not build a campaign ledger.

5. Implement the matched memory-disabled condition

Provide two conditions through the same new controller and transition machinery:

- Memory enabled: the bounded associative candidate acquires, retrieves, updates, and forgets.
- Memory disabled: the same candidate enumeration, action-generation rules, tie-breaking, innate priorities, body, sensing, energy, and transition machinery; neutral scores, with no acquired associations or eligibility trace.

Keep the standalone historical ROM reference available. Verify that the neutral controller reproduces it for matched inputs and RNG/state, while using the same new decision path as the enabled condition. Do not implement the disabled comparator as an unrelated shortcut that bypasses the new controller.

Use separate ownership for controller and any environment RNG. Memory bookkeeping should be deterministic and must not consume extra controller randomness. Once memories produce different actions, trajectories and later experiences may diverge; paired seeds do not imply identical lived histories.

Any learning-enabled but retrieval-muted diagnostic must be clearly identified as a separate engineering intervention, not mislabeled as the memory-disabled condition. Such a diagnostic is optional, not a third required implementation family.

6. Verify the mechanism without running a campaign

Add small deterministic tests covering:

- Acquisition from allowed completed transitions, retention, revision by contradictory outcomes, trace expiry, age-based forgetting, eviction, and hard capacity bounds.
- Numeric checks of the declared update equation, including duplicate keys, empty traces, W = 1, and delayed outcomes within and outside the credit window.
- No writes before the outcome; read-only retrieval/observation; no future outcome or observer metadata in decision inputs.
- Neutral-controller equivalence to the ROM across avoid, approach, persist, expiry, and explore, including next working state and RNG state.
- At a fixed current observation, energy, ROM state, and RNG state, different previously acquired histories can change the selected approach candidate and issued action. Build those histories through the update API; directly assigning desired scores is insufficient evidence of acquisition.
- Avoidance authority and inherited persist/explore behavior hold even with strong conflicting learned scores. The selected approach action and pursuit trace remain consistent across a subsequent cue-loss transition.
- At least one short integrated S0 fixture using uniform food verifies that an actual bodily outcome reaches the learner and changes retained state through the normal transition path. A separate controlled local fixture may demonstrate action influence; do not pretend it demonstrates survival improvement.
- A reappearance-boundary fixture verifies that both controller conditions receive the prepared observation, with no stale external-action decision.
- Feeding continuity, independent lifetime reset, terminal handling, reproducibility, and absence of hidden retained observer data.

Keep the existing v0.3 regression checks. Use synthetic inputs where appropriate, no model weights, and no historical campaign execution. Run the v0.3 suite plus targeted checks required by actual dependencies. Distinguish exact equality from numeric tolerance.

Report acquisition, retention, and behavioral influence separately. These engineering checks cannot establish better survival, learned food preference, learned navigation, or support for V03-H1–H4.

7. Documentation and completion

Update the experience contract, comparison plan, reuse inventory, configuration README, package README, and test README as appropriate. Record the selected first mechanism, configuration provenance, update formula, authority limits, retained-state accounting, and known perceptual aliasing/credit limitations. Keep other memory families and configurations open for later comparison.

Document a minimal usage example and the test command. Preserve the uniform-food S0 starting point and the independent energy/availability dimensions planned across S0–S3. Do not add sensory labels or food-type differences just to manufacture an easy preference result.

Keep these pending: scientific protocol and held-out comparisons, memory cost calibration, predictor/integrator integration, real encoder/latent validation, further memory families, broader memory-guided search authority, and S1–S3 execution. The implemented controller is not the complete historical v0.2 organism.

Identify the next step as specifying a small controlled S0 comparison of this candidate and its matched disabled condition, including a perceptible decision opportunity, independent lifetimes, outcome measures, and scope limits. Do not run that comparison in this task.

Review the diff, validate modified local Markdown links, run the relevant tests and git diff --check. Include this task document in version control. Make small commits and push main normally. Resolve remote divergence without overwriting work; report any conflict that requires a substantive decision.

Deliver the changed files, implemented mechanism and parameters, authority boundary, test commands and results, acquisition/retention/influence evidence, limitations, final full SHA, and push status.

Stop after this first memory implementation and its engineering verification. Do not add parameter sweeps, scientific campaigns, new senses, moving worlds, learned instinct rewrites, or a new predictor/encoder integration.
