# Task: document the biological benchmark direction from EXP-005

Work directly on `main`. Keep all documentation and commit messages in English.
Preserve unrelated edits, untracked assets and all historical scientific records.

## Objective

Integrate the supplied `BIOLOGICAL_BENCHMARK_DIRECTION.md` as a dated research
decision explaining why Seed's evaluation direction changes from EXP-005
planning onward, while its existing architecture remains the development
foundation. This is a documentation-only task.

## Work

1. Read applicable repository instructions, `docs/v0_3/README.md`,
   `ARCHITECTURE_AND_OBSERVED_BEHAVIOR.md`,
   `EXPERIENCE_MEMORY_DECISION_CONTRACT.md`, `SCENARIO_COMPARISON_PLAN.md`,
   the v0.3/package READMEs, and the relevant EXP-003/EXP-004 reports.
   The supplied note uses documentation commit
   `b78b0424c638ee0c67934d7eb04d8b601ee5c7f8` as its baseline; preserve later
   valid work rather than resetting to that commit.
2. Add the supplied note at
   `docs/v0_3/BIOLOGICAL_BENCHMARK_DIRECTION.md`. Preserve its distinction
   between the recorded direction, evidence already obtained and prospective
   decisions. Correct a factual discrepancy against authoritative code or
   records if necessary and report the correction.
3. Link it from the canonical v0.3 README, architecture synthesis and scenario
   comparison plan. Add a concise link/status note to the code-facing v0.3
   README and experiment index where useful. Add dated forward-looking notes
   without rewriting the earlier evidence snapshot as if this direction had
   preceded its experiments.
4. Explain that biological studies provide behavioral references and that
   Malik's RNN model is a separate computational comparator. The operational
   benchmark and EXP-005 protocol are still pending. No specific organism
   profile, scenario, sample size or acceptance threshold is selected here.
5. Preserve the canonical V03-H1–H4 hypotheses and historical S0–S3 scenario
   meanings. Keep installed mechanisms, acquired content and observed behavior
   distinct. State that organism/environment parameterization is a development
   goal requiring implemented mechanisms, and that measured values must remain
   distinct from modeling approximations.
6. Track this task at
   `docs/v0_3/tasks/SEED_MODEL_V0_3_BIOLOGICAL_BENCHMARK_DOCUMENTATION_TASK.md`.

## Scope and completion

Do not modify production code, add a zebrafish profile, tune parameters, repair
historical analysis exports, run simulations, or create/freeze an EXP-005
protocol. Do not download weights, biological datasets or external code. The
current task records the rationale before experimental design.

Check the documentation diff, changed local Markdown links and
`git diff --check`. Documentation-only work does not require scientific
replays or new engineering tests.

Commit the coherent documentation update and push `main` normally. Preserve
unrelated work when resolving remote divergence; report any conflict that
requires a design decision.

Deliver changed paths, a concise account of the recorded decision, checks,
final full commit SHA and push status. Stop after the documentation update.
