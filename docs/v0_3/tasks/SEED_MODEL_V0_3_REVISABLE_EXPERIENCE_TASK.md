# Task: Seed Model v0.3 — instinct-guided, revisable experience

Prepared: 2026-09-14.

Task type: a bounded engineering iteration after EXP-001. Implement one explicitly selected retrieval-representation alternative and verify its integration. No new scientific campaign is authorized by this task.

Suggested repository location for this task: `tasks/SEED_MODEL_V0_3_REVISABLE_EXPERIENCE_TASK.md`.

## Objective and working rules

Make the architectural agreement executable: instinct supplies survival priorities and initial behavior; acquired experience may change permitted choices serving those priorities; subsequent consequences can revise those choices.

The concrete intervention is a candidate-local associative key that can reuse experience across changes in surrounding visual context. Keep the existing scene-conditioned representation as the default historical reference. Verify positive retrieval, behavioral influence, and revision through the same controller and learning path.

Work directly on `main`, as agreed. Read applicable `AGENTS.md` instructions. Use English for all new or modified project content, including code, documentation, tests, messages, and commits. Preserve unrelated work, historical code, frozen protocols, configurations, manifests, and scientific results. Make small commits and push normally.

The known published starting point is `4e5a9e8b9df49931995633414fa1b69b7383c301`. Inspect the actual local and remote state before editing; this SHA is a provenance anchor, not an instruction to reset the checkout. Integrate compatible newer work without duplicating it. Report a substantive conflict rather than overwriting it.

Complete the implementation and meaningful engineering verification in this task. Do not stop at a design-only document.

## 1. Read the implemented system and preserve the pilot's interpretation

Read:

- `docs/v0_3/README.md`.
- `docs/v0_3/EXPERIENCE_MEMORY_DECISION_CONTRACT.md`.
- `docs/v0_3/SCENARIO_COMPARISON_PLAN.md` and `docs/INSTINCT.md`.
- The current v0.3 package, configuration, tests, and reuse READMEs.
- `v0_3/seed_model/associative_memory.py`, `memory_controller.py`, `instinct.py`, and `static_foraging.py`.
- The relevant existing memory, controller, lifecycle, and experiment tests.
- `v0_3/experiments/exp_001_s0_memory_pilot/PROTOCOL.md`, `config.json`, `frozen_manifest.json`, `REPORT.md`, and the relevant runner/analysis code.

Locate files in their current paths if the layout has changed.

EXP-001 completed 32 paired cases. Its report records 8,889 memory updates, 59 retained lookup hits, and 50 actual issued-action changes. The restricted-lifetime difference was +0.03125 transitions, with 63 of 64 lives reaching the 512-transition horizon.

These observations establish sparse use of acquired information under that mechanism. They do not establish that the organism evaluated instinct as more trustworthy, that memory was disconnected, that memory is useless, or that eventual survival was equivalent. The present controller already consults memory during approach.

The representation alternative below is an engineering hypothesis motivated by sparse reuse and the current exact-key construction. Its superiority is unknown. Do not optimize it against EXP-001 or report old cases as fresh evaluation evidence.

## 2. Record the architectural agreement and its current authority boundary

Update the existing experience-memory-decision contract rather than creating a competing canonical contract. Distinguish explicitly:

| Element | Role in this iteration |
|---|---|
| Innate priorities and initial strategy | Operate from birth without acquired associations. |
| Perception and bodily signals | Supply current local evidence and experienced consequences. |
| Innate memory-use wiring | Queries prior associations and permits their scores to influence a defined choice. |
| Acquired state | Changes through experience; can be retained, revised, and forgotten. |

Installing the memory-use pathway is a declared architectural choice. Learned association values and their consequences for behavior must come from permitted experience. No learned metacognitive confidence mechanism is claimed.

Keep the existing opening for this iteration:

- `avoid`, `persist`, and `explore` execute the ROM's inherited decisions unchanged.
- During `approach`, memory may rank currently visible compact candidates.
- The selected candidate uses inherited directed-action support and updates the pursuit working state consistently.
- Unknown or expired scores remain zero. Existing score ranking and tie rules remain unchanged.
- Empty or ineffective memory reproduces the reference ROM's action, mode, next working state, and RNG consumption.

Do not add a trust multiplier, a reward for using memory, a bonus for any food type, a new exploration rule, or unconditional obedience to remembered values. Do not suppress useful innate behavior to manufacture a memory advantage.

Document that a learned negative estimate reflects experienced net energy changes under the credit rule. It is not a food/non-food label. Unknown score zero is not learned positive evidence. Expiration is not evidence that a remembered relation became false.

Broader memory-guided search, pursuit abandonment, out-of-sight targets, and navigation remain separate future authority decisions. This task does not change them.

## 3. Add one selectable representation while preserving the existing one

Use a small validated configuration choice with stable names such as these:

| Representation | Key content |
|---|---|
| `scene_context_v1` | Existing ordered left/right pooled ray context, followed by candidate bearing, local ray distance, angular width, directed turn, forward command, and own energy. |
| `candidate_local_v1` | Exactly the same six candidate/action/energy fields, without the pooled surrounding-context fields. |

With the current four pools per eye, the historical key has 14 integer fields and the new key has six. Preserve configurable pooling behavior in the historical representation; do not assume every historical configuration must have exactly 14 fields.

Requirements:

1. Preserve the historical representation as the default. Configurations omitting the new selector must retain their existing behavior. Do not change EXP-001's files to add the selector.
2. Reuse the existing six fields and their exact quantization rules, units, clipping, and ordering. Do not simultaneously remove energy, change bins, add categories, or introduce approximate matching.
3. Keep the complete binocular observation and existing segmentation available to the ROM and candidate extraction. Omitting context from a memory key must not crop perception or change `full_strip_v1`.
4. Select the representation explicitly for a lifetime. Do not mix representations in one store or silently reinterpret previously acquired entries. Document the compatibility boundary; reject incompatible supplied state at the appropriate public boundary if such reuse is supported.
5. Use the same learner, controller, and transition implementation for both representations. Avoid a duplicated controller or a general plugin framework.
6. Validate unknown configuration values. Ensure new configurations can be recorded and reconstructed with an explicit representation identity.

Keep the existing reference values unchanged: capacity 16, trace horizon 3, trace decay 0.5, learning rate 0.5, retention maximum age 12 completed transitions, and the inherited quantization parameters.

Keep the existing post-transition update, normalized delayed credit, expiry, deterministic eviction, zero initialization, and RNG behavior. This task changes the representation, not the learning equation, decision authority, memory budget, or world.

The new representation deliberately merges experiences that share local candidate/action/energy bins. It can also merge situations whose different surroundings matter. Document this perceptual aliasing as a limitation; do not add hidden identities to repair it.

Equal entry counts do not mean equal storage costs. Report key dimensions, entry/trace bounds, and logical retained fields separately from Python overhead and computational work. Do not invent a conversion to bodily energy.

## 4. Preserve the causal boundary and matched controls

Keep the existing order:

1. Activate due environment events and construct the current permitted observation.
2. Evaluate the ROM and retrieve previously acquired information.
3. Issue one permitted action.
4. Resolve movement, collisions, contact, consumption, metabolism, energy clamping, and exhaustion.
5. Update memory once from the completed bodily consequence.

The current transition's outcome cannot influence its own action. Querying memory must not refresh retention or train it; existing query accounting may advance.

Memory receives only local ray-derived features, own energy, the relevant proposed/issued action, and completed energy change through the existing boundaries. Keep global pose, layouts, object/food identities, yields, availability, schedules, true target distances, realized displacement, contact labels, and observer records outside the controller and learner.

Feeding continues the same life. Birth resets acquired memory and ROM working state independently. Preserve immutable lifetime ownership and the final update on exhaustion.

For each representation, the disabled condition must use the same candidate enumeration, motor generation, tie rules, body, sensors, energy, and transition path, with neutral scores and no acquired associations or eligibility trace. Verify that both disabled variants are behaviorally equivalent to the current neutral control.

Keep v0.2 as the historical instinct reference. The matched v0.3 control is required for later memory comparisons because the v0.3 feeding and energy resolver differs from v0.2.

## 5. Verify acquisition, reuse, and revision as separate properties

Add focused deterministic tests and reuse existing coverage. Parameterize applicable existing checks rather than copying the entire suite.

### Historical compatibility

- Verify representative historical keys and quantization boundaries against independently obtained frozen reference outputs.
- Verify that an old configuration with no representation selector resolves to the historical behavior.
- Check neutral-controller action, mode, working state, and RNG equivalence for both representations across the inherited modes.
- As one bounded integration regression, reproduce saved EXP-001 case 000 for both arms using the legacy/default representation and compare canonical JSON life records. Preserve large integer seeds exactly. Use temporary output; do not regenerate the frozen manifest or overwrite scientific artifacts. A replay is a regression check, not another independent replicate.

### Positive experience can be retrieved and influence a permitted action

- Start with empty acquired memory and build a short training history through the normal decision/completion APIs. Associate each consequence with the candidate and action actually selected.
- Use controlled local observations and bounded bodily consequences. Keep energy and working-state progression internally consistent.
- Demonstrate that a retained positive association can be queried later and can change the actual issued approach command relative to the matched ROM proposal.
- At a controlled decision point, compare acquired and empty histories while holding current observation, energy, ROM state, and RNG state fixed. Label controlled probes as probes, not as naturally occurring continuous lives.

### Reuse across changed surrounding context

- Construct two synthetic binocular observations where the relevant candidate's six quantized fields remain identical but at least one historical pooled-context field changes.
- Verify that the historical keys differ while the candidate-local keys match. Check that segmentation still presents the intended decision opportunity and does not introduce an avoidance override.
- Demonstrate retained retrieval across that change for the candidate-local representation. Also verify the historical exact-key miss for the corresponding controlled history; do not claim this predicts a world-level advantage.
- Include an explicit aliasing check: differing observations can share the candidate-local key, and the learner aggregates their experienced consequences without inventing object identity.

### Contrary evidence can revise behavior

- After acquiring a positive association, provide a bounded, internally consistent sequence of less favorable permitted consequences for the relevant issued choices.
- Show revision of the retained value and a subsequent change in permitted selection when its ranking warrants it. Verify this happens through learning updates while the entry is retained, rather than merely waiting for expiration or replacing the table.
- Derive numerical expectations from the unchanged update rule. Do not assign desired Q values directly, reward rejected alternatives as if executed, or insert a scripted switch into the controller.
- Confirm that later favorable experience can revise the association again when the relevant choice is encountered. Avoid an irreversible blacklist.

### Boundaries and integrated S0 behavior

- Retain meaningful coverage of delay credit, bounded storage, expiry, eviction, reset, exhaustion, and read-only retrieval semantics for both key formats.
- Verify that strong acquired scores cannot supersede inherited avoidance, persist, or explore authority.
- Exercise the new representation through a short normal S0 fixture to confirm physical energy consequences reach the correct acquired state exactly once, including feeding continuity.

Synthetic sensory/consequence tests establish mechanism behavior. They do not establish natural food preference, adaptation to a changed physical world, survival improvement, or V03-H1–H4. If a fixture uses controlled exposure, declare it. A scientific environmental-reversal experiment is not part of this task.

Run the v0.3 suite and the bounded compatibility regression. Use exact comparisons where appropriate and explain numerical tolerances. Do not run additional evaluation cases or historical campaigns.

## 6. Make the behavior inspectable without feeding diagnostics back

Reuse existing observer outputs. Add only the minimal diagnostics needed to distinguish a retained positive, zero, or negative value from an absent/expired association, and to identify the scores used in the current selection.

If existing immutable state and outputs already support that distinction, use them without changing production output schemas. Otherwise add backward-compatible observer information and tests for its meaning. An observer may retain detailed records; the organism may not acquire a hidden history through those records.

Keep these distinctions in documentation and verification:

- An update is not a retrieval.
- A retrieval is not necessarily a positive remembered outcome.
- A different score or key is not necessarily a different issued action.
- Action influence is not necessarily behavioral improvement.
- Revising an association is different from expiring it.

Do not implement a dashboard, campaign ledger, or broad diagnostic framework here.

## 7. Update documentation, provenance, and the follow-up boundary

Update the existing contract and relevant READMEs to describe both representations, explicit selection, historical default compatibility, tests executed, storage differences, and limitations. Include a minimal installation/usage/test example. Keep V03-H1–H4 provisional and in their canonical document.

Correct stale current-status language: EXP-001 has been completed, while no new scientific comparison has been executed by this task. Preserve historical statements in their original context.

Record the next scientific step as a prospective comparison of the two representations with matched disabled control under one declared S0 condition. Before that future run, define fresh evaluation cases, disjoint smoke cases, configuration provenance, outcomes, and analysis. Address the known survival ceiling explicitly when choosing outcomes; preserve EXP-001's original primary endpoint and report. Changes in scarcity, retention, capacity, authority, or food quality must be separately declared interventions.

Keep the longer scenario progression: uniform-food S0 first; later variable appearance, moving food, and moving non-food objects. Food yield and availability remain independent dimensions across scenarios. Other memory families remain open candidates.

Add a short future-direction note in the canonical design README: Seed Model is intended to become a public experimental laboratory inspired by [Virtual Fly Brain](https://www.virtualflybrain.org/), with inspectable simulations, reproducible comparisons, and eventual programmatic access through an API and/or MCP. Distinguish VFB's anatomical/connectomic resource from Seed's simulated organisms. This is a presentation/access goal; do not build or deploy the website, API, or MCP now.

## 8. Record the known EXP-001 smoke issue without rewriting history

The frozen runner's smoke path selects the first two evaluation-manifest cases at a shorter horizon, although the report describes smoke cases as disjoint.

Verify this narrowly by reading the existing runner, manifest, and saved smoke/evaluation records. Compare the saved prefixes; no simulation rerun is needed for this check. If confirmed and not already documented, add a concise dated erratum outside the frozen experiment directory, for example `docs/v0_3/EXP_001_ERRATA.md`, and link it from the current experiment index.

State that smoke records were excluded from evaluation totals but initial cases and controller RNG streams overlapped. Do not infer retuning without evidence. Preserve the original report, runner, configuration, manifest, and result bytes. Require genuinely disjoint smoke generation in the future experiment task; do not retrofit EXP-001.

## 9. Delivery and stopping point

Review the diff, validate changed local Markdown links, run the relevant tests and `git diff --check`. Confirm that frozen EXP-001 artifacts and historical versions remain unchanged. Track this task document in the repository.

Deliver:

- Implemented representation choice and the exact behavioral authority retained.
- Changed files and provenance, including historical-default compatibility.
- Test commands/results and the bounded case-000 replay result.
- Separate evidence for acquisition, positive retrieval, action influence, and revision.
- Known aliasing, storage, scope, and scientific limitations.
- Any confirmed erratum and remaining follow-up requirements.
- Final full commit SHA and normal-push status.

Do not add parameter sweeps, a new memory family, an EXP-002 execution, moving worlds, new senses, predictor/integrator work, model downloads, or public infrastructure. Stop when this selectable representation and its revisable use of experience are implemented, documented, verified, committed, and pushed.
