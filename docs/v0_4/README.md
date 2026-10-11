# Seed Model v0.4

## Revision D3 — shared-world foundation

EXP-001 is the first v0.4 implementation: two separately instantiated EXP-005-style
organisms in a shared resource world. It is a bounded feasibility pilot, not evidence
for cooperation, competition, flocking, or a formal hypothesis result.

The planning request referenced a prior D3 record, but no `docs/v0_4/README.md` was
present in the baseline checkout. This record is therefore the implemented D3 decision
record, not a reconstruction of an absent one.

### Decisions

- Organisms have separate RNGs, energy, sensing, working state, associative memory,
  anchors, and lifecycle.
- B hides companion body geometry only; C includes it as ordinary opaque ray geometry.
  Both retain contact and common resources.
- No agent-facing controller receives labels, simulator IDs, global coordinates,
  companion state, or observer target data.
- The pilot uses eight independently seeded matched bundles and four worlds each.
- Findings use the Emergence Ledger: resource/contact outcomes are world/inter-agent
  interaction; all controller dispositions are hard-coded instinct or acquired state;
  visualization is not behavior.
