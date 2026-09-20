# Task: Seed Model v0.3 — document the architecture and observed behavior

Work directly on `main`, as agreed. Keep all implementation, documentation,
comments and commit messages in English. Preserve unrelated changes and
historical code, contracts, frozen inputs, results and supplied untracked files.

## Objective

Incorporate the supplied architecture diagram and evidence synthesis into the
project documentation. Explain what instinct, orientation and memory each
provide, how they interact, and which system-level behaviors EXP-003 and
EXP-004 actually support.

This is a documentation task. Complete it through review, commit and normal
push. Do not run another experiment, change controller behavior, tune any
parameter, download weights or create a Colab notebook.

## Supplied material

Use the attached `SEED_V0_3_ARCHITECTURE_DOCUMENTATION.zip`, containing:

- `ARCHITECTURE_AND_OBSERVED_BEHAVIOR.md`
- `seed_v03_architecture.svg` and `seed_v03_architecture.png`
- `build_diagram.py`
- this task file

The synthesis is grounded in results published through
`b6f5e45a49dbfc1a6c1c78eb3e1d64fd3f5a0f3e`. Read the current repository before
editing; do not reset it to that commit or replace later valid work.

## 1. Check the relevant sources

Read applicable `AGENTS.md` instructions and the existing:

- `docs/v0_3/README.md`
- `docs/v0_3/EXPERIENCE_MEMORY_DECISION_CONTRACT.md`
- `docs/v0_3/ORIENTATION_AND_FOOD_PLACE_MEMORY.md`
- `v0_3/README.md`, `v0_3/seed_model/README.md`, `v0_3/experiments/README.md`
- EXP-003 and EXP-004 `REPORT.md` and `PROTOCOL.md`
- The corresponding per-arm analysis summaries where needed to check numbers
- Relevant controller, recovery, orientation, memory and transition code

Treat the actual code and frozen records as authoritative if wording in the
supplied synthesis needs a correction. Report any such correction. This read
is not a reason to start another broad engineering-verification cycle.

## 2. Add the canonical synthesis and diagram assets

Create:

- `docs/v0_3/ARCHITECTURE_AND_OBSERVED_BEHAVIOR.md`
- `docs/v0_3/figures/seed_v03_architecture.svg`
- `docs/v0_3/figures/seed_v03_architecture.png`
- `docs/v0_3/figures/build_diagram.py`

Use the supplied material. Adjust its image, PNG and generator links to the
`figures/` destinations. Keep the editable Mermaid view in the Markdown file.
The generator is documentation tooling only; it must not add a runtime
dependency to the organism. Its only plotting dependency is Matplotlib.

The document must distinguish:

- Installed ROM, blockage recovery and return/search rules.
- Orientation as ideal newborn-relative motion integration.
- Acquired associative scores versus an acquired spatial destination.
- Simulator state, permitted bodily feedback and observer records.
- A programmed steering rule versus a learned route.
- Component behavior versus patterns observed from the complete system.

Preserve the authority order and post-transition update timing. Explicitly
state that feeding preserves the current life and that positive net energy,
not a food identity or nominal yield label, triggers anchor acquisition.

## 3. Record the findings with their limits

Include the per-arm reserve/survival tables and the exact named EXP-003 primary
contrast. Include EXP-004's near-high survival contrast and near-balanced
source use, together with its primary Q estimate and interval.

Use calibrated wording:

- Recovery escaped the specified corner starts; the full composition improved
  reserve maintenance and sustained food access in the evaluated S0 worlds.
- EXP-003 spatial minus local reserve was +0.0328677, with all 64 paired
  differences positive.
- EXP-004 near-high survivors at 1,024 were 43/64 recovery, 59/64 local and
  64/64 spatial. Every spatial life consumed from both sources.
- EXP-004 did not support a positive second-half allocation shift toward the
  source assigned higher yield: Q = -0.000916, interval [-0.002167, 0.000336].
- Associative-memory effects depended on the food condition.
- Longer observation exposed later outcomes; it does not alone prove greater
  learning. Different experiments' case IDs are not matched pairs.

Do not claim learned route planning, optimal navigation, learned nutritional
preference, universally beneficial memory, indefinite survival or separately
identified causal effects for every component.

Keep nominal food yield, capped absorption and net bodily gain distinct. Keep
the limited meaning of “emergent” explicit: whole-life patterns produced by
the composition, not recovery/return rules invented by the agent.

There is a known EXP-004 analysis-export key collision that overwrites the
spatial-minus-local reserve entry with another spatial contrast. Use the
named EXP-003 contrast and EXP-004 per-arm summaries here. Do not repair the
analysis, regenerate frozen artifacts or silently quote the overwritten
entry as part of this documentation task.

## 4. Make the documentation internally consistent

Link the new synthesis from the canonical v0.3 README, the code-facing v0.3
README, the package README and the experiment index where useful. Add a brief
root README status entry only if it fits the existing structure.

Correct present-tense status statements that still say only EXP-001 ran, that
EXP-003 evaluation is pending, or that no scientific comparisons exist.
`ORIENTATION_AND_FOOD_PLACE_MEMORY.md` currently retains chronological stage
notes that say implemented mechanisms or completed evaluation are pending.
Keep useful historical stage notes clearly labeled as historical and add an
accurate current-status section with links; avoid rewriting the historical
record as though later findings were known earlier.

Keep V03-H1–H4 as the existing canonical hypotheses; this synthesis is not a
retroactive preregistration or proof that all hypotheses have been confirmed.
Preserve the existing distinction between the implemented motion integrator
and the still-pending inherited neural predictor/integrator and real encoder
validation.

Record the agreed future direction briefly: local execution for the current
phase; possible Colab use for the final moving-food scenario; food following
a controlled trajectory hidden from the seed, without another prey agent yet.
Do not turn this note into a new protocol or infrastructure implementation.

Track this task under
`docs/v0_3/tasks/SEED_MODEL_V0_3_ARCHITECTURE_AND_FINDINGS_DOCUMENTATION_TASK.md`.

## 5. Verify and deliver

Review the documentation diff, resolve the changed local Markdown links,
check the SVG/PNG render if changed, and run `git diff --check`.
Documentation-only edits do not require scientific replays or a full test
campaign. Use only checks needed for the files you changed.

Make small coherent commits and push `main` normally. Resolve routine remote
divergence without overwriting work; report a conflict that requires a design
decision. Preserve the user's untracked patch and checkpoint cache.

Return a concise summary of the new documentation, corrected stale status,
checks, changed paths, final full SHA and push result. Stop when this
documentation update is complete.
