# EXP-001 errata

## 2026-09-15 — smoke-case overlap

Inspection of the frozen runner, manifest, and saved records confirms that the smoke path used
evaluation cases `000` and `001` at its shorter 32-transition horizon. The saved smoke records
are exact prefixes of those evaluation records, so their initial states and controller RNG
streams overlapped. Smoke records were excluded from the evaluation totals. This evidence does
not establish retuning.

The original protocol, runner, configuration, manifest, report, and result bytes remain frozen
and unchanged. Future experiment tasks must generate genuinely disjoint smoke cases before
evaluation.
