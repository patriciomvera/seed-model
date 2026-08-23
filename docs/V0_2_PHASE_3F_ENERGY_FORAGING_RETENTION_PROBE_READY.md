# V0.2 — Phase 3-F retention probe: readiness record

**Date:** 2026-08-23 · **Identity:** `swm-p3f-0.3-energy-foraging-retention-probe-v1`
**Diagnostic specification SHA-256:**
`d190a9879a193b67d0e0939243db46a125e15cd6563f8eb8fb1fb75edbd30c90`
**Preregistration:**
[`V0_2_PHASE_3F_ENERGY_FORAGING_RETENTION_PROBE.md`](V0_2_PHASE_3F_ENERGY_FORAGING_RETENTION_PROBE.md)

> **The real probe was not run.** No `retention-probe` execution, no `local-probe` with the
> real encoder, no natural foraging episode, no training outside focused synthetic tests, no
> formal campaign, no exposure or acceptance gate, no token, no notebook. The frozen DINOv2
> encoder was never loaded. Every number below is either measured on the labelled fixture
> encoder, recomputed from a committed artifact, or an explicitly labelled projection.

> **Updated 2026-08-23.** The birth defect that blocked the run is fixed: the integrator is
> now seeded from the registered `model_seed` inside a scoped RNG fork. The preflight passes
> and the probe is cleared to run. §6 records what the gate requires now.

---

## 1. What was implemented

| File | Change |
|---|---|
| `v0_2/seed_world/phase3f_energy_retention.py` | **new** — the frozen specification, the measurement rules, the passive observer, the passivity gate, the scalar-only serializer, the append-only writer |
| `v0_2/seed_world/phase3f_energy_credit.py` | three optional hooks, all no-ops when unobserved |
| `v0_2/seed_world/phase3f_energy_agent.py` | one optional landmark hook in the lived loop |
| `v0_2/seed_world/phase3f_energy_run.py` | `run_retention_probe`, `retention_preflight`, `acceptance_gate`, `assert_expected_population`, `assert_reproducible_initialization` |
| `v0_2/seed_world/phase3f_energy_config.py` | `MODE_RETENTION_PROBE` only |
| `v0_2/seed_world/phase3f_integrator.py` | `build_integrator(condition, seed=...)` — a scoped RNG fork; architecture untouched |
| `v0_2/seed_world/phase3f_energy_agent.py` | passes the registered `model_seed` to the integrator |
| `v0_2/seed_world/phase3f_agent.py` | the superseded path inherits the same correction |
| `v0_2/tests/test_phase3f_agent_birth.py` | **new** — 23 tests pinning deterministic birth |
| `v0_2/tools/run_phase_3f_energy.py` | the `retention-probe` subcommand |
| `v0_2/tests/test_phase3f_energy_retention.py` | **new** — 51 focused tests |

**No scientific parameter changed.** `settings_sha256()` still recomputes to
`5c4275b15f591d77843f4d7cd385e592d85c9c3a61e7ca995fafdf0ce9177c97`, asserted by test. Energy
dynamics, hunger, `R_FOOD`, `gamma`, the Monte Carlo targets, the optimizer, the learning rate,
gradient clipping, update ordering, episode counts, bootstrap rules, exploration, candidate
actions, food geometry and schedule keys, world and model seeds, the perception pipeline, the
encoder, the lineage, the morphology, the horizon and the terminal ordering are untouched. No
replay, consolidation, `FED` reservoir, class balancing, extra reward or persistent episodic
memory was introduced.

---

## 2. The passive-observer architecture

```
run_retention_probe
  └─ retention_preflight            recomputes 4 parent hashes, live settings hash,
     │                              git SHA, clean tree, structural passivity,
     │                              initialisation reproducibility      <-- before the encoder
     └─ run_local_probe(observer_factory=...)       the SAME function, not a copy
          └─ run_foraging_episode(observer=...)
               │  note_transition   after the lived store, before z_lr/error_prev advance
               └─ learn_from_episode
                    before_sweep    every prediction read BEFORE any step
                    note_step       binds the norm clip_grad_norm_ already returned
                    after_sweep     the same frozen inputs re-read AFTER the sweep
          └─ after_episode / finalize   retention + action coupling on every earlier bank
```

Three properties carry the design.

**The observer is told, never asked.** Every hook receives what the loop already computed. No
hook returns a value the live path consumes, so the observer cannot reach the selected action,
the trajectory or the terminal verdict.

**The observed configuration cannot drift.** `run_retention_probe` calls `run_local_probe`
itself rather than a copy of it, under `shape_for('local-probe')` verbatim.

**Unobserved is the registered path.** Every hook defaults to `None`. With no observer
attached the executed code is byte-for-byte what it was at `7c9d1e7`.

### 2.1 Why `no_grad` was not treated as sufficient

Dropout draws from the RNG and batch normalization mutates running statistics even under
`torch.no_grad()`. `assert_no_stateful_forward_ops` inspects all 23 submodules at run time and
**refuses to read the live module** if any is present. The three observed modules carry none —
`DriveValue` is `Linear`/`GELU`, `TwoEyeIntegrator` keeps its `GRUCell` state in the caller's
tensor, and the forward model's only normalizer is `LayerNorm`, which holds no running
statistics — so no isolated diagnostic copy was needed. The check runs anyway.

### 2.2 The gradient norm cost nothing

`clip_grad_norm_` already computed and returned the pre-clip total norm, and the return value
was being discarded. The instrumentation is a name binding. There is no second clip, no second
backward pass, and the clipping itself is the registered one.

---

## 3. Measurements implemented

* **Immediate write** — per transition: target, predicted value, absolute and squared error,
  before and after the sweep. Per trajectory: pre/post MAE and MSE, target-weighted value
  trace, early-half trace, all four deltas, count and fraction moved toward target,
  value-head parameter-delta norm, per-transition loss and gradient norm.
* **Retention** — after every subsequent training episode and at the end of learned training:
  later updates elapsed, later episodes elapsed, intervening phase/index/outcome, MAE, MSE,
  current trace, early-half trace, retention ratio, change since the previous reading.
* **Action coupling** — at `floor(k(T−1)/7)` landmarks: lived-action score and rank, top
  action, top-two margin, lived-minus-median, top-action change; both channels separated.
* **Episode level** — for all 47: outcome, length, steps, total and mean loss, gradient-norm
  min/mean/max, parameter-delta norm, positive and zero target counts.

Undefined denominators (`< 1e-12`) are reported as `null`. Never zero, never one.

---

## 4. Test results

| Suite | Result |
|---|---|
| Focused retention tests | **55 passed** |
| Focused agent-birth tests | **23 passed** |
| Complete v0.2 suite | **846 passed** |
| v0.1 | not run — nothing under `experiment/` changed |

No historical test was weakened, deleted or scoped down.

### 4.1 The deterministic A/B

The same miniature job — FED, STARVED, FED, STARVED, STARVED at a 12-transition forced-outcome
horizon on the fixture encoder — runs twice, observed and not. Required bit-identical, and
observed bit-identical: selected actions, action sources, fallback reasons, poses, terminal
events, transition counts, per-pass losses and mean errors, credit summary, integrator /
forward-model / value-head parameter hashes, both optimizer-state hashes, and the final model
state. Encoder and renderer call counts are equal, counted by wrapping both.

The only difference is the diagnostic sidecar.

The gate is also tested from the failing side: a `1e-3` nudge to one value parameter must
raise `PassivityViolation`, and a module carrying `Dropout` or `BatchNorm1d` must be refused
rather than read.

### 4.2 Passivity assertions

Around every observer call, asserted byte-identical: parameter hashes (three modules), buffer
hashes, live gradient hashes (with `None` distinguished from a zero tensor), optimizer-state
hashes (credit and predictor), module training modes, and digests of the Python, NumPy and
PyTorch RNG streams. `assert_banks_untrained` additionally proves the optimizer step count
equals the lived transition count exactly, so a replayed bank would be caught by arithmetic.

---

## 5. Runtime and memory projection

Measured per-operation on this machine at `TORCH_NUM_THREADS` as configured:

| Operation | Cost |
|---|---|
| Value-head forward (a retention re-read) | 222 µs |
| One 15-candidate scoring (action coupling) | 19.3 ms |
| One passivity snapshot | 18.9 ms |

Projected against the original run's population (13 `FED` banks, Σ T = 558, 47 episodes,
≈ 323 bank-observations):

| Component | Count | Time |
|---|---|---|
| Value re-reads | 17,122 | 3.8 s |
| Candidate scorings | 2,688 | 55.3 s |
| Passivity snapshots | 168 | 3.2 s |
| **Total overhead** | | **≈ 62 s ≈ 1.0 min** |

**Expected runtime ≈ 57.3 min**, against the original **56.3 min**, well inside the 90-minute
ceiling. Zero additional encoder calls, which is why the overhead is small: landmark re-scoring
reuses the latent it already holds.

**Memory overhead ≈ 1.7 MiB**: 558 KiB of banked beliefs, 416 KiB of landmark beliefs and
latents, and a 768 KiB per-episode transient store that is cleared at every episode boundary.
Against the original run's 0.91 GiB peak this is not a material change. The serialized artifact
is projected at well under 2 MB, scalars only.

---

## 6. Stop and invalidation conditions

### 6.1 The birth defect is fixed, and the preflight now passes

`build_agent` used to construct the integrator before any `torch.manual_seed` call, so the GRU
cell drew from ambient global torch RNG. `build_integrator(condition, seed=...)` now takes its
draw inside `torch.random.fork_rng`, seeded from the registered `model_seed`.

| Module | Initial hash at the probe seed | vs the historical probe |
|---|---|---|
| `forward_model` | `af10d9980a7bc093e62a2a8474a583ccadabb91784a890335df382b653df8da1` | **identical** |
| `value` | `543448857138d798786b6e2901f7283f0bf22e9441386b597dfdfc9277ae68e0` | **identical** |
| `integrator` | `7dd79f0a5a93e81d572fed9ef2b89983df5d9cf4340245768357742b0baa3834` | different, reproducible |

`assert_reproducible_initialization` runs inside the preflight, before the frozen encoder
loads, and checks all four required properties: repeated construction agrees, construction
after unrelated RNG consumption agrees, the caller's RNG state is preserved, and the
instrumented/uninstrumented miniature runs stay bit-identical (§4.1). All pass.

The historical probe is **not** reconstructed and no seed was searched for that would
reproduce it. It stands as a one-off exploratory organism; this run is a different realized
organism under an identical configuration.

### 6.2 What the run must still satisfy

The same food schedule hash, settings hash, protocol version, data namespace, run shape,
condition set, parameter counts and zero consolidation calls; the same episode counts; natural
outcomes only; passive instrumentation throughout; no additional encoder calls attributable to
retention measurement; `EXPLORATORY_DIAGNOSTIC_ONLY`; `verdict: null`.

**Not required:** reproducing the historical probe's initial or final model hashes, its `FED`
count, or its learned behaviour. If the organism produces fewer or more than thirteen natural
feeding events, that is the result, and every naturally `FED` trajectory it produces is
analysed.

### 6.3 Markers, which are never conflated

| Marker | Meaning |
|---|---|
| `EXPLORATORY_DIAGNOSTIC_ONLY` | configuration held and the trace may be read |
| `INVALID_INSTRUMENTATION_NOT_PASSIVE` | configuration drifted, or the observer moved something |
| `INVALID_PREEXISTING_INITIALISATION_NONDETERMINISM` | the agent's birth stopped being reproducible — a regression in the organism |

### 6.4 On any invalidation

Preserve the failed attempt append-only. Do **not** interpret retention. Do **not** rerun with
adjusted parameters. Report the discrepancy.

### 6.5 Other refusals, all before the encoder loads

A changed `run_result.json`, `food_schedule.json`, `credit_audit.json` or live settings hash; a
dirty source tree; a stateful forward operation in an observed module; an existing
`retention_trace.json` at the target path.

## 7. The run

```bash
cd v0_2
python tools/run_phase_3f_energy.py retention-probe --encoder real
```

**Expected Git SHA:** the tip of `feat/phase-3f-hunger-driven-agent` after the deterministic
birth correction is committed. Confirm with `git rev-parse HEAD`; the preflight refuses a dirty
tree and records the live SHA into the artifact as `source_git_sha`.

**Expected output location:**

```
v0_2/experiments/phase_3f_energy_foraging_v1/_retention_probe/
    swm-p3f-0.3-energy-foraging-retention-probe-v1/attempt_000/
        retention_trace.json      the scalar-only diagnostic sidecar
        run_result.json           the observed probe's own result, in its own directory
        food_schedule.json        regenerated identically, in its own directory
```

The original probe's directory is **not** written to. A retry claims `attempt_001`; nothing
overwrites anything.

**Exit codes:** `0` reproduced, `3` diverged (marker names the cause), non-zero raise on a
preflight refusal.

`--encoder`, `--out-dir` and `-h/--help` are the only flags the CLI accepts. There is no
`--token`, and no scientific value is a flag.

---

## 8. What the run may and may not say

Even on a clean run, the diagnostic can describe an internal causal mechanism **within that
single deterministic run**. It establishes no population-level claim, no foraging competence,
and no verdict. It resolves neither **O7** nor **O8**, and `authorize_formal` still raises for
every input before any token is examined. No case in the interpretation table is classified
today, because no measurement exists yet.
