# Seed Model v0.5 · EXP-002

Open **results/Seed-EXP002.html** in a modern desktop browser. No installation or network access is needed. The default view is 001 C with random returns and ID 2 selected. Choose ID 1 for a contrasting outcome. In the Outcomes tab, select any replay or export a table of the current visibility and return settings.

- [Results and survivor IDs](RESULTS.md)
- [Rules recorded before intervention runs](PROTOCOL.md)
- [Codex task and Windows reproduction](CODEX.md)

## Evidence guide

World names use case, visibility, return schedule and offered ID in that order. B hides peers while retaining their physical presence. C shows them. R uses random points on the original food orbits. F retains the original clock. Suffix 0 denotes the shared control. Suffixes 1–5 identify the recipient of an opportunity. The input and output files use the original English project conventions.

| File in results | Contents |
|---|---|
| summary.csv | 16 case-level comparisons and 4 aggregate rows. Each aggregate reuses four controls. |
| matched.csv | All 80 single-ID comparisons. Positive delta means survival only under the offer. |
| worlds.csv | All 96 groups, including every final survivor ID. |
| individuals.csv | All 480 lives. First, second and first_pos_update are transition numbers. An empty event field means it never occurred. |
| captures.csv | All 4,173 awards and an indicator for a positive associative update on the same step. |
| returns.csv | All 4,147 reappearances. Coordinates refer to the start of the transition. |
| traces/*.json.gz | Raw frames, controller action records, collisions, food awards, memory update markers, return locations and final state plus RNG digest. The raw frame winners and contact indices are zero-based. CSV and HTML IDs are one-based. |
| design.json, digests.json, validation.json | Input provenance, raw JSON hashes and checks against the original pilot. |

## Reproducibility

A full second run yielded identical JSON digests for all 96 worlds, identical CSVs and an identical viewer. The second version verifies two package marker files in the complete parent checkout. The first run used a reduced checkout without those docstring-only files. No simulation rules changed. The original receipt, digests, code and eight additional spot checks are retained under audit. The supplied results and source use the second version. SHA256SUMS covers the package except itself.

The HTML embeds its data. The analysis can regenerate viewer_data.json when needed. It is excluded from the archive to avoid duplication. JavaScript playback logic and frame decoding were tested with a local canvas harness over all 80 comparisons. The actual Windows browser layout still needs local verification.
