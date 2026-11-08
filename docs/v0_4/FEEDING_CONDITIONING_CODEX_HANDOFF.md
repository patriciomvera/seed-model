# Codex handoff: EXP-006 — feeding, conditioning and action selection

Date: 2026-11-08 (America/Santiago). Execution target: the owner's local Windows checkout, directly on `main`.
This brief hands off the work; it is not the frozen protocol or a result.

**Question.** Can a solitary organism use its own prior favorable and unfavorable encounters to change its next action and continue feeding autonomously? The relevant case includes a sole visible candidate: a lower score alone cannot end an approach in EXP-005.

## Local execution and source of truth

1. In the Codex desktop app, use the existing local checkout (normally `C:\seed-world-model`). Verify the repository identity, current branch, working-tree status and relationship to `origin/main` before editing. Work directly on local `main`; fetch and fast-forward safely when possible. Preserve unrelated local changes, especially v0.3. Do not switch to a worktree, reset, force-push or broadly stage/stash. If local or upstream changes genuinely conflict, preserve them and report the specific conflict.
2. Implementation, smoke tests, evaluation, analysis and rendering run on this machine. No Codex Cloud run, GitHub Actions evaluation, hosted worker or external compute. GitHub is for source control. A remote-only session must not stand in for the local runner. Use a conservative local CPU worker count and resumable, hash-validated checkpoints.
3. Read [the design registration, especially section 7](FEEDING_CONDITIONING_PREREGISTRATION.md), [the learning-authority note](LEARNING_AUTHORITY_AND_ZEBRAFISH_NOTE.md), [the EXP-005 protocol](../../v0_4/experiments/exp_005_color_association/PROTOCOL.md), and [the v0.3 experience-memory contract](../v0_3/EXPERIENCE_MEMORY_DECISION_CONTRACT.md). Historical EXP-005 results are pinned at `ceb751e79445e4a4e1334c72c2de6d46d346449d`. Read `AGENTS.md`; all new project artifacts are in English. The Noble reading note is interpretive context, not an endpoint.
4. Create `v0_4/experiments/exp_006_feeding_conditioning/` plus scoped tests and documentation. Extend the actual inherited controller and world through experiment-local code. Do not edit sealed historical runtimes, configurations, checkpoints or findings.

## Implement one comparison

- **Reference:** EXP-005 C+ selector in the new solitary world (not the old paired cohort).
- **Candidate, learning enabled:** implement one bounded change that lets learned evidence select a genuine alternative to an approach, even with a single candidate. Review the existing v0.3 relative-action selector before writing new machinery. Prefer a physically distinct reorientation using legal motor commands. Preserve the inherited fallback in the absence of usable evidence, respect recovery arbitration, and leave room for favorable experience to strengthen approach. Decide and document one exact candidate; do not run a sweep or select among variants using evaluation data.
- **Candidate, learning disabled:** identical alternative actions, non-associative state, fallback, exploration rule if any, sensing, physics and resources. Disable only the stated acquisition/retrieval pathway. This is not a completely memoryless organism.

Only local perceptions, the organism's own issued actions and permitted bodily feedback may influence learning. Do not supply object labels, a green-good/red-bad rule, simulator contact identities or observer diagnostics. Do not turn every negative net reserve change into a veto: ordinary metabolism also lowers reserve. Declare the credit rule, memory bounds and retention, authority and tie-breaking. If attribution or retention changes along with action selection, report the combined intervention.

Use counterbalanced food/obstacle colors, matched initial conditions and random-stream assignments, the inherited food supply, costly octagon contact episodes, and unchanged sensing/physical limits. Keep favorable and adverse consequences distinct from metabolism in the observer ledger. No peer, migration drive, sensory expansion or resource tuning in this experiment.

## Freeze before evaluation

Complete **all six items in section 7** in an executable, prospective protocol: exact intervention and controls; assay and environment; sampling/workload; metric algorithms; numerical decision thresholds; analysis and provenance. Routine design decisions within that registration are delegated to local Codex. Record their rationale.

- Separate controlled conditioning probes from autonomous feeding. State whether the probe measures cue–outcome or action–outcome learning. Fix familiarization, pre-experience choice, acquisition, and a later probe without the immediate consequence (or a matched equivalent). Specify when learning is enabled and which state is retained. Compare pre/post changes with the matched disabled control. Arrange actual choice opportunities for both directions; a ceiling on approach cannot demonstrate positive conditioning.
- Freeze a fixed, justified number of fresh independent case bundles, counterbalancing, disjoint engineering seeds, stopping and missing-exposure rules. Define estimators, paired uncertainty, minimum meaningful effects for both directions, minimum informative exposure, a feeding/survival floor and non-degradation margins **as numbers**. Freeze rules for ambiguous visual cues, overrides, inactivity, deaths, and representative playback selection. Smoke data may check that the assay works; never inspect final seeds' outcomes to set thresholds.
- Use only the engineering partition for preflight. Check inherited reference behavior, disabled-control parity in the absence of acquired evidence, signed credit to eligible issued actions, the sole-candidate case, actual movement after a changed command, observer non-interference, counterbalancing, hash/resume behavior and exact energy balances. Run meaningful focused and applicable regression tests locally. Disclose engineering changes.
- Commit the executable protocol, implementation, tests, config, seed manifest and analysis rules on `main`. Record the snapshot SHA and hashes before the first evaluation case. Validate this freeze on the local machine. If a required freeze item or integrity check cannot be met, stop before collection and identify the concrete gap. Otherwise proceed directly through local evaluation, validation, analysis and replay without waiting for another handoff.

## Report and decision

Retain every assigned case, including no exposure, no capture, exhaustion and invalid records. Case bundles are the unit of replication. Report exposure → lived consequence → credited memory → later retrieval → alternatives and final authority → issued action → realized motion/contact → feeding. Include the denominator for each conditional measure; fewer contacts or an altered ranking alone cannot establish learning.

For each autonomous life: 1,024 transitions; restricted mean reserve with zero tails after exhaustion; captures, absorbed energy, longest capture-free interval including the terminal tail, late feeding at transitions 769–1,024, and exhaustion/survival. Report paired contrasts and uncertainty. Apply the registered gate: favorable **and** unfavorable behavioral effects, adequate autonomous feeding, **and** valid evidence. Report null, harmful, imprecise or uninformative outcomes as such. Do not extend the cohort, tune the world, change endpoints or reseal to rescue a result. Even a solitary pass does not establish group-migration readiness.

Provide local synchronized side-by-side playback of all three arms, one organism per panel, at the same transition. Default trails off; distinguish the colors actually rendered in each world and label their counterbalanced mapping for the observer only. Include pause/step, energy, capture/contact markers, and a way to inspect the selected action versus realized movement.

Finish with the snapshot and final commits, exact PowerShell reproduction/resume commands, test results, assigned/completed counts, local paths to report, playback and checkpoints, and the decision on the feeding prerequisite. Commit scoped source, protocol, results summary and provenance; push normally to `origin/main` without triggering remote simulation. Keep large raw records/checkpoints local with a hash manifest. Do not substitute an idealized example for a recorded run.
