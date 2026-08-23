# attempt_000 — externally interrupted, no result

**Status:** `INCOMPLETE_EXTERNALLY_INTERRUPTED` · **Date:** 2026-08-23
**Identity:** `swm-p3f-0.3-energy-foraging-retention-probe-v1`
**Source Git SHA:** `95b86fed5e81d365a7a1ff1c751ecd9399afba35`

This attempt produced **no scientific result** and is interpreted for nothing. It is kept
because retention-probe attempts are append-only: a failed or interrupted attempt is preserved
exactly where it fell, and a rerun claims a **new** directory rather than resuming or
overwriting this one. The run that follows it is `attempt_001`.

## What happened

The probe was launched at 18:19 local time and its operating-system process was stopped
externally at approximately 18:34, roughly fifteen minutes in, while it was still inside the
natural bootstrap. Nothing in the organism, the instrument or the gate failed.

| | |
|---|---|
| Preflight | **passed** — all four parent hashes recomputed and matching, working tree clean |
| Frozen encoder | loaded (223 weight tensors) |
| Progress reached | bootstrap episode 8 of a 32 cap, 2 natural `FED` |
| `run_result.json` | **absent** — never written |
| `retention_trace.json` | **absent** — never written |
| Interpretation | **none**; there is no measurement here to interpret |

## What this directory contains

Only `food_schedule.json`, written at the start of the run before any episode. Its content
hash is `704224d026ca346117f16d0af2be3adfd6b28ac4e7b6be93c367d805429ee480` — byte-identical to
the committed original local probe's schedule, which is the pairing working: the interrupted
run faced the same worlds and the same food placements as the run it observes.

## Why this is not a retry of a scientific result

No parameter, seed, threshold, food geometry or episode count was changed, and none may be.
The organism is now born deterministically from its registered `model_seed`, so a rerun at the
same commit re-walks the same trajectory; there is no alternative draw to select between. This
attempt yielded no outcome at all, so the run that follows it is a restart of an interrupted
execution, not a second sample chosen after seeing a first.
