# EXP-004 execution deviation — 2026-10-17

The first attempted collection at prospective commit
`a554ab441cdeaa732af4dd6a052d4aabc6318bef` wrote one complete K0 world,
then its validator rejected the first inactive tail at transition193 because
strict JSON hashes distinguish 0 from 0.0. All ledger fields were exactly
numerically equal. No second world or cohort analysis was executed under that
identity. This was not unfavorable-outcome stopping.

Preserved identity:
`d343dc8a8a23b704886da9aa11853de6b3e4422741f9ad0f86fbd9702d414c9c`.
The original snapshot and actual seal are byte-preserved in
attempts/d343dc8a8a23b704886da9aa11853de6b3e4422741f9ad0f86fbd9702d414c9c/.
Its original checkpoint/failure remain under results/<that identity>/.
The completed final cohort must use the new prospective snapshot and identity;
the first-attempt checkpoint is excluded, not pooled, overwritten or relabeled.

The repair changes only ledger validation to exact per-field numeric equality.
Source and checkpoint integrity hashes remain strict. The preserved checkpoint
passes the repaired full validator unchanged, confirming no ledger discrepancy.
The added terminal-tail fixture also alters a nonzero debit deliberately and
requires rejection. No adapter, organism, resource, geometry, cost, release,
seed, analysis definition or stopping-rule changes were made. The unchanged
fixed cohort restarts under a new commit/seal, including its first K0 world.

For source reproduction of the initial failed attempt, use commit a554ab4 and
its archived execution record/snapshot. Do not substitute the final seal into it.
