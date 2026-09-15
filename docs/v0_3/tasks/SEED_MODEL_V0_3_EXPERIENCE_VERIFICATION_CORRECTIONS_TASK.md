# Task: Seed Model v0.3 — focused experience verification corrections

Prepared: 2026-09-15.

Starting reference: `ce3dad254068619ce7a44cb4d84c22239cf54e9f` in `patriciomvera/seed-world-model`.

Work directly on `main`, preserve unrelated changes, follow applicable `AGENTS.md` instructions, and write all project content in English. Inspect the actual checkout and remote state; do not reset to the reference SHA or duplicate newer work.

## Objective

Correct two identified verification/contract gaps and confirm the candidate-local representation through the existing S0 transition. Preserve both representations, the historical default, learning equation, reference parameters, ROM authority, body, sensors, food physics, and frozen scientific artifacts.

Do not run a scientific campaign or change the memory mechanism to satisfy a test.

## Review evidence and limits

Read `v0_3/tests/test_associative_memory.py`, `v0_3/seed_model/associative_memory.py`, `memory_controller.py`, `static_foraging.py`, and the current experience contract.

Two findings were reproduced against the published source:

1. `test_candidate_local_contrary_and_later_favorable_experience_revise_selection` passes while its first and third calls to `complete` supply the alternative key even though the preceding decision selected the ROM candidate. Only the second completion credits the actual selected key. This demonstrates externally supplied value changes and subsequent ranking, but does not establish the requested acquisition/revision/reacquisition chain through executed choices.
2. Representation mismatch is checked inside `score` and `update_after_transition`, but the controller can return before either is called. An enabled candidate-local controller accepts scene-context state in `avoid` and `explore`; a disabled controller accepts it in `approach`. The unconditional documentation claim that incompatible supplied state is rejected is therefore too broad for the implementation.

The first finding concerns a test fixture. It does not show that the production S0 loop credits unexecuted actions. The second concerns invalid supplied state, not evidence that the published pilot used mixed representations.

Review method: an isolated copy used the two published modified modules over the unchanged earlier package. The relevant test body was executed unchanged with observation wrappers recording selection and completion keys. The full pytest suite was not rerun in the review environment because pytest was unavailable. The reported 33 passing tests remain the original Codex run's result.

## 1. Replace the revision fixture with consistent executed experience

Build the acquired history through normal controller decision/completion calls:

- Every completion must receive the immediately preceding decision's `selected_key`, mode, and returned memory state. Assert this relationship in the fixture.
- If a particular candidate must be encountered, construct a declared controlled observation in which the controller actually chooses it. Do not assign credit to a rejected candidate, preload a desired value, or substitute a key after selection.
- Track energy continuously through each training sequence: the next `energy_before` follows the preceding completed `energy_after`. Carry ROM working state consistently and stay within valid energy bounds.
- Independent fixed-input decision probes may inspect acquired states, but label them as probes and keep their controlled inputs separate from the evolving training sequence. Query-side accounting must remain consistent.
- Demonstrate positive acquisition, retained retrieval, actual action influence, contrary revision while the entry remains retained, and favorable revision after a real subsequent encounter. Assert numerical values or expected inequalities from the declared update rule and compare actual actions rather than relying only on `selection_source` labels.
- Include at least one such acquired-history sequence using the unchanged reference learning settings: capacity 16, trace horizon 3, trace decay 0.5, learning rate 0.5, and retention age 12. Simpler one-step equation fixtures may remain, explicitly identified as isolated checks.

Keep the fixture short and deterministic. Controlled sensory/consequence sequences are engineering checks; do not describe them as natural survival, food preference, or physical environmental adaptation.

## 2. Enforce representation compatibility at the controller boundary

Validate supplied memory representation against the controller configuration at the start of both `decide` and `complete`, including disabled and non-approach paths. Validate before calling the ROM, consuming RNG, advancing counters, or returning supplied state.

Reuse one small validation helper. Preserve the existing behavior when `decide` receives no supplied memory: initialize fresh state for the controller's configured representation. Keep the learner-level checks as appropriate.

Add focused tests for incompatible state during approach, avoidance, exploration, persistence, and disabled operation, including disabled completion. Verify rejection leaves caller-owned state and RNG unchanged. Also verify valid empty state and omitted state continue to work.

This change rejects invalid state reuse. It must not alter valid actions, ranking, learning, or historical-default behavior. No state migration, automatic format conversion, or broader configuration framework is needed.

## 3. Cover candidate-local integration through S0

Parameterize or extend the existing short integrated outcome test so both representations run through the normal S0 controller path. For the candidate-local case, use the unchanged reference memory settings and verify:

- The memory format and credited selected key are correct.
- The completed bodily consequence updates the acquired state exactly once.
- Feeding continues the same life; a new life starts with independently owned empty memory of the correct representation.

Reuse existing physical fixtures and appropriate lifecycle checks. Do not create a runner or new world condition for this correction.

## 4. Verification, documentation, and delivery

Update the test documentation and contract only where needed to describe the evidence accurately. Retain the EXP-001 erratum and preserve all frozen artifacts.

Run the focused tests and full v0.3 suite. Run the bounded EXP-001 case-000 canonical replay for both historical/default arms once as the compatibility gate, using temporary output. Do not regenerate manifests or overwrite saved results. Validate changed documentation links and run `git diff --check`.

Track this task in the established `docs/v0_3/tasks/` directory. Make small commits and push `main` normally. Resolve compatible remote changes without overwriting work; report conflicts requiring a substantive decision.

Report changed files, verification results, the selected-key/credit evidence, representation-boundary checks, default-parameter S0 coverage, legacy replay results, remaining limitations, final full SHA, and push status.

Stop after these corrections. The next substantive task remains the prospective S0 comparison of scene-conditioned memory, candidate-local memory, and matched memory-disabled control with fresh evaluation cases and disjoint smoke cases.
