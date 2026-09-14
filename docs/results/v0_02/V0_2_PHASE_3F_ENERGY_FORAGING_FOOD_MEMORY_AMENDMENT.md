# V0.2 — Phase 3-F Amendment F-M: Bounded Food Memory

**Status:** `EXPLORATORY_DIAGNOSTIC_ONLY — authorizes no formal run, resolves no open decision.`

**Date:** 2026-08-29 · **Phase id:** `phase_3f_energy_foraging_v1` (unchanged — this opens no
new phase) · **Arm:** `v02_binocular`

**Condition identity:** `swm-p3f-0.3-energy-foraging-food-memory-probe-v1`
**Derived from:** `swm-p3f-0.3-energy-foraging-retention-probe-v1` (the deterministic
retention-probe organism), under the unchanged protocol
`swm-p3f-0.3-energy-foraging-exploratory`.

This is a **concise amendment**, not a new protocol and not a decision document. It registers
one condition and the two mechanism changes that define it. Everything it does not name is
unchanged.

---

## 1. What this responds to

The committed retention probe measured, on one deterministic seed, that the food value the
agent acquired did not survive:

| Finding | Control value |
|---|---|
| Immediate write succeeded | **6 / 10** trajectories |
| Long bouts (`T > 34`) written | **0 / 4** |
| Median material write surviving at end of learned training | **8.8%** |
| Observations after `STARVED` that reduced the trace | **145 / 197** |
| Observations after `FED` that reduced the trace | **0 / 45** |
| Lived-action mean rank (chance `8.0`, 15 candidates) | **8.209** |
| Classification | `write followed by interference` |

That finding is closed. This amendment does not reopen, reinterpret or re-run it.

---

## 2. The mechanism — FROZEN for this condition

### 2.1 One-slot capacity

The agent owns a bounded episodic memory of feeding with capacity **exactly one episode**.
It stores only what the value learner already consumes: **detached beliefs**, the **lived
hunger values**, the **Monte Carlo food targets**, an **episode identity** and a
**trajectory length**. It stores no image, no encoder output, no gradient, no optimizer state
and no checkpoint — refused by type, before anything is retained.

It is not a replay buffer. There is no sampling, no priority, no consolidation phase and no
second capacity knob, and the absence is asserted by parsing the module's own source rather
than promised in prose.

### 2.2 Replacement rule

1. The memory starts empty. A newly built or reset agent remembers nothing.
2. Only a **natural `FED`** episode may write it.
3. A **`STARVED`** episode never writes it and never clears it.
4. A **forced or synthetic** outcome never enters — the smoke fixtures cannot reach it.
5. A natural `FED` episode **replaces** the previous memory. Capacity stays one.
6. It persists across the bootstrap → learned-training boundary.
7. Frozen evaluation may read the learned model and the memory; it may not write, replace or
   clear it. The frozen copy's memory refuses all three.
8. It is serialized with a checkpoint and restored on reload, proved exact by a content hash
   over the stored beliefs, hungers and targets, so a resumed agent has not forgotten its
   last food encounter.
9. Resetting or building a new agent clears it.

### 2.3 The atomic episode update

The registered learner took **one optimizer step per transition**, sweeping the bout in
reverse. It is replaced, for this condition only, by **one episode-level batch update**:

| Case | Loss | Steps |
|---|---|---|
| `FED` | `mean` value loss over the complete current `FED` trajectory; the trajectory is then stored as the new memory | 1 backward, 1 clip, 1 step |
| `STARVED`, no memory yet | `mean` value loss over the current `STARVED` trajectory | 1 backward, 1 clip, 1 step |
| `STARVED`, memory exists | `0.5 · mean(current STARVED loss) + 0.5 · mean(stored FED memory loss)` | 1 backward, 1 clip, 1 step |

The two episodes carry **equal weight regardless of their lengths**: a 4-transition feeding is
not outvoted 48:1 by a 192-transition starvation. The stored episode is replayed **at most
once per current episode**. A `FED` episode does not replay the memory — it learns from
itself, and replaying the older feeding as well would double-count it.

`0.5 · mean((V − G)²)` over a trajectory is exactly the mean of the registered per-transition
`0.5 · (V_t − G_t)²`. Only the number of optimizer steps taken over that arithmetic changed.

---

## 3. What is unchanged — INHERITED FACT

Verified by test, not asserted:

* **Perception and encoder lineage.** `PERCEPTION_LINEAGE_NAMESPACE = swm-p3f-0.1-exploratory`,
  frozen encoder untouched, Step Zero not re-run. The condition introduces **no extra encoder
  or renderer call** — the same forced script costs byte-identical perception under both
  learners.
* **Birth.** Deterministic initial hashes are identical in both conditions: forward model
  `af10d9980a7bc093…`, value head `543448857138d798…`, integrator `7dd79f0a5a93e81d…`.
  Building a memory agent leaves the caller's RNG stream byte-identical.
* **Reward and credit.** `gamma = 0.95`, `R_FOOD = 1.0`, `R_STARVED = 0.0`, the same Monte
  Carlo targets `G_t = γ^(T−1−t)·R_FOOD` / `0`.
* **Optimizer lineage.** Same value architecture, same `AdamW`, same learning rate `1e-4`,
  same weight decay, same `grad_clip_norm = 1.0`, same clipping call.
* **Energy, hunger and embodiment**; **forward-model and integrator learning**; the **15
  action candidates**; the **world, layouts, roles and food schedule**; the bootstrap rule,
  checkpoint schedule, exploration rates and episode counts.
* **The registered per-transition learner** is preserved and still exercised, so historical
  artifacts remain reproducible. It is subclassed, never edited.

---

## 4. Hashes and lineage

### 4.1 Applicable hashes, recomputed 2026-08-29

| Artifact | SHA-256 | Moved? |
|---|---|---|
| Registered settings (`settings_sha256`) | `5c4275b15f591d77843f4d7cd385e592d85c9c3a61e7ca995fafdf0ce9177c97` | **no** |
| Credit manifest | `e79b5bc05d45640dd8a173e3d681bc95ade8eaad3c949e46282fe422c9b56a51` | **no** |
| Retention diagnostic specification | `d190a9879a193b67d0e0939243db46a125e15cd6563f8eb8fb1fb75edbd30c90` | **no** |
| Food-memory manifest (**new**) | `3785922c5c673c029285faa5ead30ed348cad55244ca2f8afe2340ab71ea9259` | new |

The registered configuration hash deliberately **does not move**. The mechanism is a learner
and a mode, not a configuration value, so the control's preflight still recognises the
configuration it observed, and the two conditions remain comparable. The new mechanism carries
its own hashed declaration instead.

### 4.2 Control artifacts — read-only, never rewritten

| Artifact | SHA-256 |
|---|---|
| `retention_trace.json` | `fa6f9e811ed13b9b4ebd823f3747bd8fabce9fe61888cad7b2bdd28eac81e67c` |
| `retention_analysis.json` | `00929b0d55b85fdab6d4b9136ac6876bf584de2c6d94267c5e3d4e59c60b59c7` |
| `food_schedule.json` | `704224d026ca346117f16d0af2be3adfd6b28ac4e7b6be93c367d805429ee480` |

The food-memory condition writes into its own append-only directory,
`_food_memory_probe/swm-p3f-0.3-energy-foraging-food-memory-probe-v1/attempt_NNN/`, so no
control artifact is reachable from it.

The comparison instrument re-derives the control's published headline numbers from the
control's own committed trace and refuses to run if any of them moves. That is what makes the
two sides comparable: both are measured by the same code, and a definition cannot be reshaped
after the fact to flatter the new condition.

### 4.3 Source lineage

| | |
|---|---|
| Parent result | `results(v0.2): record the food-memory retention probe` at `fd61f80` |
| Parent condition | `swm-p3f-0.3-energy-foraging-retention-probe-v1`, `attempt_001` |
| New modules | `seed_world/phase3f_energy_memory.py`, `seed_world/phase3f_energy_analysis.py` |
| New mode | `python tools/run_phase_3f_energy.py food-memory-probe --encoder real` |
| Perception lineage | unchanged, `swm-p3f-0.1-exploratory` |

---

## 5. Claim boundary — FROZEN

The strongest permitted reading of this condition's probe is exactly:

> The bounded food memory improved or failed to improve the persistence and behavioral use of
> naturally acquired food value under the registered local probe.

Not permitted, under any result: general food-seeking competence; any population-level
statement; any claim about the historical probe's organism; any resolution of open decision
**O7** or **O8**. One seed, one deterministic run, reduced counts, no preregistered threshold,
`verdict: null`.

The number of natural feeding encounters the world hands this organism is a **result to be
accepted**, not a target. No seed is selected, no parameter adjusted and no run retried in
response to an outcome. A restart is permitted only after an external technical interruption,
with the identical deterministic organism, and must be disclosed in the result.

Trajectories are **not** expected to match the control's after learning begins: the memory
changes the value head, and the value head scores the actions. What must match — and what the
acceptance gate compares — is the configuration.

If the memory persists but actions stay at chance, that is a reportable result. It would
identify the next problem without invalidating the memory mechanism.

---

## 6. What this amendment does not do

* It opens **no** new phase, protocol or campaign, and mints **no** token.
* It resolves **no** open decision; **O7** and **O8** remain open and the formal gate stays
  shut.
* It changes **no** committed scientific artifact, and rewrites **no** historical record.
* It weakens **no** historical test. The superseded per-transition optimizer-step expectation
  is not deleted — it is asked of each learner by its declared granularity, so the registered
  path still asserts exactly what it always asserted.
* It touches **no** sealed or confirmatory split, and adds **no** scientific parameter to any
  command line.
