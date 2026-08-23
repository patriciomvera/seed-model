# V0.2 — Phase 3-F energy foraging: food-memory retention probe (preregistration)

**Date:** 2026-08-23 · **Identity:** `swm-p3f-0.3-energy-foraging-retention-probe-v1`
**Diagnostic specification SHA-256:**
`ded0a8bdbaa6161a0faeadad26fac1a076fb0c8c18fb277eed9ecffab250008d`
(amendment A1, §11 — supersedes `e12e7c2c…`; **no measurement changed**)
**Parent protocol:** `swm-p3f-0.3-energy-foraging-exploratory`

> **`EXPLORATORY_DIAGNOSTIC_ONLY`.** This is a passive observational instrument, not a new
> scientific phase, not a formal campaign, not an acceptance gate, and not a replacement for
> the local probe it observes. It is **not** authorized to resolve open decision **O7** or
> **O8**. Every artifact it produces carries `verdict: null`, and a test asserts that the
> verdict field cannot be set to anything else.

**This document is written before the instrumentation and before any measurement exists.**
Its purpose is to fix what will be measured, and how, while no result can influence the
choice. §5 records the measurement rules; the specification hash above binds them.

---

## 1. Provenance — the premises this diagnostic stands on

Every identity below was **recomputed**, not copied from prose. The repository's artifacts
are stored in the standard `{"content": …, "manifest_sha256": …}` envelope, and the recorded
hash is the canonical hash **of the content**, recomputed here with
`seed_world.provenance.sha256_of` rather than read out of the stored field.

| Item | Value | Verified |
|---|---|---|
| Branch | `feat/phase-3f-hunger-driven-agent` | yes |
| Local tip = remote tip | `7c9d1e71ea3b6d0443f85599d482ee39d48123da` | yes |
| Working tree | clean | yes |
| `origin/main` | `b6b4cf38b6dcc144723aeab7fd27882b333d2940` | untouched |
| Formal campaign / Phase 3-F notebook | none | yes |
| Observed probe identity | `swm-p3f-0.3-energy-foraging-local-probe-v1` | matches |
| Settings SHA-256 | `5c4275b15f591d77843f4d7cd385e592d85c9c3a61e7ca995fafdf0ce9177c97` | live config recomputes to this |
| `run_result.json` | `c7e3da766ba889a5d50612e3e945990ddf24a251d4df08b70163912014d6e754` | recomputed from content |
| `food_schedule.json` | `704224d026ca346117f16d0af2be3adfd6b28ac4e7b6be93c367d805429ee480` | recomputed from content |
| `credit_audit.json` | `3d0c9a8f4de0a974ea0cf8429030b342a325a1578df56f2c5037191b5a4c729d` | recomputed from content |

The previous local probe and the credit audit are **unchanged**. This diagnostic adds an
observer beside them; it rewrites nothing and reinterprets nothing.

---

## 2. The question, and why the existing evidence cannot answer it

The completed audit established, exactly: 47 two-eye training trajectories, 13 `FED` and 34
`STARVED`; 558 positive-target transitions against 6,528 zero-target transitions; that most
`FED` trajectories received material early-state targets, so the food teaching pulse did
**not** generally disappear through discounting; that the value loss takes one optimizer step
per transition; and that each `FED` trajectory is consumed once and then discarded. It also
established what was **not** preserved: no pre/post value prediction, no per-transition
error, no per-episode loss, no gradient norm, no action margin, no selection record.

The hypothesis this instrument is built to test — **and not to encode** — is:

> A naturally `FED` experience may be written into the value function immediately, but its
> trace may be weakened or erased by subsequent `STARVED` updates before it produces stable
> food-directed behavior.

Three sub-questions follow, and the instrument is designed around exactly those three:

1. **Is a naturally `FED` experience written into the value function at all?** (§5.1)
2. **Is that write retained, or eroded, by the episodes that follow?** (§5.2)
3. **Does any retained value reach action selection?** (§5.3)

**Naming discipline.** The one-transition terminal signal is called the **food teaching
pulse**, the **terminal food reward**, or the **food-memory trace**. It is a scalar with a
one-transition lifetime. It is not oxytocin, and it is not a hedonic state.

---

## 3. The causal order the instrument must not disturb

Traced from the implementation, not from prose. `run_foraging_episode` executes, per
transition `t`:

```
 1. integrate            b_t = Integrator(z_lr_t, intero(h_t, a_{t-1}, e_{t-1}), b_{t-1})
 2. select NOMINAL       bootstrap -> patrol; else eps -> patrol; else
                         score_candidates(b_t, z_lr_t, E_t, e_{t-1}) -> select_candidate
 3. EFFECTIVE action     a_eff = apply_energy(a_nom, E_t)
 4. predict              CausalLoop.predict(b_t, z_lr_t, a_eff)     [pre-update parameters]
 5. act                  env.step_body(...) -> pose', collided, realized
 6. contact verdict      env.is_contact(food, pose')                [world physics]
 7. observe              z_lr_{t+1} = encode(render(...))
 8. score                CausalLoop.score(z_lr_{t+1})               [pre-update prediction]
 9. forward-model update CausalLoop.update()                        [one step, this transition]
10. store                buffer.append(LivedTransition(b_t.detach(), E_t, h_t, ...))
                         >>> the retention observer's transition hook fires HERE <<<
11. terminal branch      BD.step tests contact BEFORE depletion; FED or STARVED
```

and then, **once, after the terminal verdict**:

```
12. lived = buffer.close()
13. targets = monte_carlo_returns(T, fed)      FED: G_t = gamma**(T-1-t); STARVED: 0.0
    >>> observer.before_sweep  — every prediction read BEFORE any step <<<
14. for t = T-1 down to 0:                     reverse order, batch size 1
        predicted = value(belief_t, hunger_t)
        loss      = 0.5 * (predicted - target).pow(2).mean()
        zero_grad -> backward -> clip_grad_norm_(1.0) -> step
        >>> observer.note_step — records the ALREADY-COMPUTED loss and clip norm <<<
15. >>> observer.after_sweep — the same frozen inputs re-read AFTER the sweep <<<
```

Four facts from this trace shape every decision below.

* **The value loss consumes exactly `(LivedTransition.belief, LivedTransition.hunger_t)`.**
  The instrument captures that pair and no approximation of it.
* **The sweep runs in reverse and steps as it goes**, so its own in-pass readings are
  contaminated for every transition but the terminal one — the limitation the audit recorded
  at §10.4. Reading all `T` predictions *before* the sweep starts removes that contamination
  entirely, which is why the pre-update hook is at step 13 and not inside the loop.
* **Only the value head receives the food teaching pulse.** The integrator and the forward
  model are trained by prediction error alone (step 9), and never see the food target. This
  is why §5.3 separates the two channels.
* **`clip_grad_norm_` already computes and returns the total gradient norm**, and the return
  value is currently discarded. The instrument binds that existing return value to a name. It
  adds **no second clipping operation** and no extra backward pass.

---

## 4. What is frozen, and what is forbidden

**Unchanged, by reuse of `shape_for('local-probe')` verbatim:** energy dynamics, hunger,
`R_FOOD`, `gamma`, Monte Carlo targets, optimizer, learning rate, gradient clipping, update
ordering, number of episodes, bootstrap rules, exploration, candidate actions, food size and
placement, food-schedule keys, world seeds, model seeds, perception pipeline, encoder,
lineage, morphology, horizon and terminal ordering. `settings_sha256()` must still recompute
to `5c4275b1…`, and a test asserts it.

**Not introduced, today or by this instrument:** replay, consolidation, a `FED` reservoir,
class balancing, additional rewards, persistent episodic memory. The instrument measures
whether those might eventually be needed. It does not implement them.

---

## 5. The frozen measurements

Everything in this section is fixed **before** the instrumentation exists. The machine-readable
form is `RETENTION_SPEC` in `v0_2/seed_world/phase3f_energy_retention.py`, whose canonical
hash is `ded0a8bdbaa6161a0faeadad26fac1a076fb0c8c18fb277eed9ecffab250008d` — the value in
this document's header. A test asserts the two agree, so the measurements cannot drift after
a result is seen. That test is what caught amendment A1 (§11) rather than letting it pass
silently.

**Observed population.** Every naturally `FED` two-eye (`hunger_two_eye_integrated`) *training*
trajectory — bootstrap and learned alike, since `run_local_probe` passes `learning=True` to
both and both reach the same `learn_from_episode`. Excluded: the `random_walk_baseline`
condition (it has no learner), the 16 frozen-evaluation episodes (no backward pass), forced
fixtures, and the hunger-diagnostic probes.

### 5.0 Shared numerical rules

| Rule | Definition |
|---|---|
| Early half of a bout | `t in range((T + 1) // 2)` — the first half, rounding up |
| Target-weighted value trace | `sum(G_t · v_t) / sum(G_t)` |
| Moved toward its target | `(v_post − v_pre) · (G_t − v_pre) > 0` — a prediction that did not move is not counted |
| Undefined denominator | `abs(denominator) < 1e-12`, or non-finite |
| Undefined result | reported as `null`. **Never** substituted by 0, by 1, or by a clipped stand-in |

A `STARVED` trajectory has every target exactly `0.0`, so its weighted trace is **undefined**
rather than zero. That distinction is the whole reason the rule is written down here.

### 5.1 Immediate writing

For every naturally `FED` trajectory, the exact detached inputs the value learner consumes are
preserved in memory. Immediately **before** the existing sweep, and again immediately
**after** it, the same frozen inputs are evaluated and these are recorded per lived
transition: Monte Carlo target, predicted value, absolute error, squared error.

Per trajectory: pre-update MAE and MSE; post-update MAE and MSE; target-weighted predicted
value mean; early-half target-weighted mean; the immediate change in each; the number and
fraction of states whose prediction moved toward its assigned target; the value-head
parameter-delta norm across the sweep; per-transition loss; and per-transition gradient norm,
taken from the return value of the **existing** `clip_grad_norm_` call.

### 5.2 Retention and interference

After **every** subsequent two-eye training episode, and once more at the end of learned
training, every earlier `FED` bank still under observation is re-read. Per bank per
observation: number of later learner updates elapsed; number of later episodes elapsed; phase
and index of the intervening episode; whether that episode was `FED` or `STARVED`; current MAE
and MSE against the original `FED` targets; current target-weighted trace; current early-half
trace; retention relative to the immediate post-`FED` value; and the change since the
preceding measurement.

Retention ratio `= (trace_now − trace_pre) / (trace_post − trace_pre)`. When the immediate
write denominator is zero or numerically negligible the ratio is **`null`**, not fabricated.

This supports separate descriptive summaries after a `FED` episode, after a `STARVED` episode,
after 1, 4, 8 and 16 later episodes, and at the end of learned training.

**The observer never trains on a bank.** Banks are probes. `assert_banks_untrained` proves the
optimizer step count equals the lived transition count exactly, so a replayed bank would be
caught by arithmetic rather than by inspection.

### 5.3 Action coupling

Up to eight deterministic lived-state landmarks per `FED` trajectory:

```
floor(k * (T - 1) / 7)      for k = 0 ... 7,   deduplicated, sorted
```

Short trajectories deduplicate rather than pad, so every landmark is a state the agent
actually occupied. Only what is needed to re-score the existing fifteen candidates is
retained — belief, `z_lr_t`, energy, previous prediction error, and the lived nominal action.
**No renderer call and no encoder call is made for any retention measurement.**

Per landmark: score of the action actually taken; its rank among the fifteen candidates;
top-ranked action identity; top-two score margin; the lived-action score minus the median
candidate score; and whether the top-ranked candidate changed since the previous reading.

Measured **before** the `FED` value update, **immediately after** it, **after each subsequent
training episode**, and at the **end of learned training**.

Two channels are recorded separately:

1. **value-head response on the actual lived transition** — `V_food(b_t, h_t)` on the exact
   value-loss input;
2. **end-to-end candidate score** through the current forward model, integrator and value
   selector.

The separation matters because the forward model is trained by prediction error and never
receives the food target directly. A persistent value trace that does not move a candidate
ranking is a *coupling* result, and only the two-channel split can show it.

**Diagnostic scores never replace or influence the action the live organism selects.** They
are computed after the fact, from stored inputs, and their return value reaches nothing.

### 5.4 Episode-level optimization effects

For every one of the two-eye training episodes — `FED` and `STARVED` alike — scalar summaries
only: outcome; trajectory length; number of optimizer steps; total and mean loss; gradient-norm
min/mean/max; value-head parameter-delta norm; number of positive and zero targets.

This is what allows the rare `FED` sweeps to be compared against the later `STARVED` sweeps.
**Step count is not gradient weight**, and the record says so in its own body: with AdamW,
per-parameter second-moment normalization and per-step clipping, update magnitude is not
proportional to the target.

---

## 6. Output restrictions

The runtime observer may hold detached tensors in memory. It serializes **only** scalars and
identifiers.

Never serialized, and refused by `assert_scalar_only` walking the record before it is written:
latents, hidden-state tensors, raw images, encoder outputs, model weights, optimizer states,
checkpoints, gradients, machine identifiers, caches.

The artifact is `retention_trace.json`, in the standard hashed envelope. Its schema carries the
diagnostic identity; the diagnostic-specification hash; the source Git SHA; the parent artifact
hashes; configuration and lineage identities; passivity-gate results; the exact `FED` contact
times recovered by deterministic replay; per-trajectory scalar write measurements; per-episode
retention measurements; action-coupling scalar measurements; aggregate summaries;
`EXPLORATORY_DIAGNOSTIC_ONLY`; and `verdict: null`.

**Append-only.** A new attempt claims `_retention_probe/<identity>/attempt_NNN/`. `write_trace`
raises rather than overwriting an existing file, so a failed attempt is preserved exactly where
it fell and can never overwrite the original probe or a sibling attempt.

---

## 7. Passivity is a hard gate

The observer must change **none** of: parameters; buffers; optimizer state; gradients used by
learning; module training/evaluation modes after observation; Python, NumPy or PyTorch RNG
state; action selection; trajectory; terminal outcome; number or order of optimizer steps;
final model hashes.

`torch.no_grad()` is used, and is explicitly **not** treated as sufficient. Dropout draws from
the RNG and batch normalization mutates running statistics even under `no_grad`, so
`assert_no_stateful_forward_ops` inspects every observed submodule at run time for dropout,
batch/instance normalization, module-owned recurrent state and running-statistic buffers, and
**refuses to read the live module** if any is present. The three observed modules were traced
and contain none — `DriveValue` is `Linear`/`GELU` only; `TwoEyeIntegrator` holds its
`GRUCell` state in the caller's tensor rather than in the module; the forward model's only
normalizer is `LayerNorm`, which keeps no running statistics — but the check runs anyway rather
than trusting that paragraph.

Every observer entry point is bracketed by `PassivitySnapshot`, which asserts byte-identical:
parameter hashes; buffer hashes; optimizer-state hashes; live gradient hashes (with `None`
distinguished from a zero tensor); module modes; and digests of all three RNG streams. A
violation raises `PassivityViolation` and marks the run `INVALID_INSTRUMENTATION_NOT_PASSIVE`.

The organism is **not** refactored to make it observable. The changes to the existing modules
are optional hooks that default to `None`, and with the observer absent the executed code path
is identical to today's.

---

## 8. Tomorrow's real-run acceptance gate

Implemented now, **executed later**. The run is valid only if it reproduces the original local
probe exactly in every scientific output that should remain deterministic. The expected values
are recovered **from the original artifact**, never from abbreviated hashes in prose:
food-schedule hash; bootstrap `READY` point; `FED`/`STARVED` totals; transition totals; update
totals; learned block outcomes; evaluation outcomes; collision summaries within exact stored
precision; final integrator, forward-model and value-head hashes; and every other stored model
state hash.

Also required, exactly:

| Requirement | Value |
|---|---|
| Two-eye training trajectories | **47** |
| Naturally `FED` | **13** |
| `STARVED` | **34** |
| Value updates | **7,086** |
| Known bootstrap contacts (transitions to contact) | **5, 34, 184, 25** |
| Known learned block-3 contact | **42** |
| Forced outcome | none |
| Consolidation calls | **0** |
| Fallback substitution caused by observation | none |
| Additional encoder calls attributable to retention | **0** |

### 8.1 A blocking finding: the gate cannot currently pass

**This was discovered while building the instrument, and it is not caused by the instrument.**

`build_agent` constructs the integrator **before** any `torch.manual_seed` call:

```python
integrator    = IN.build_integrator(condition)              # no seed: ambient global RNG
forward_model = PR.build_predictor(belief_dim, seed=...)    # torch.manual_seed(seed)
value         = VL.build_value(belief_dim, seed=...)        # torch.manual_seed(seed + 104729)
```

So the GRU cell's weights are drawn from whatever global torch RNG state happens to exist at
that moment, while the predictor and value head seed explicitly and are ambient-independent.
Measured against the committed original probe, at the same seed, in a fresh process:

| Module | Reproduces the original probe's initialisation? |
|---|---|
| `forward_model` | **yes** — `af10d998…` |
| `value` | **yes** — `54344885…` |
| `integrator` | **no** — original `4a92cc6f…`, fresh build `b4863f1b…` |

Because the integrator shapes every belief, and every belief feeds both the forward model's
prediction error and `V_food`, a divergent integrator makes all three *final* hashes diverge
too. The same non-determinism is directly observable in the engineering smoke: at the
**unmodified** parent commit `7c9d1e7`, repeated runs in one process produced value-head
hashes `af7a7f7f…`, then `3c0b9171…`, then `3c0b9171…`.

Consequences, stated plainly:

* Tomorrow's run **cannot** reproduce the original probe's final hashes, and its acceptance
  gate as written above **will not pass**.
* That failure would say nothing about the observer. Its cause predates every line of
  instrumentation, and the deterministic A/B (§7, and the test suite) shows the observer
  changes nothing *within* a process.
* Reporting it as `INVALID_INSTRUMENTATION_NOT_PASSIVE` would be a false accusation against
  the instrument and a false clearance for the real defect.

**How the gate handles it.** Two markers exist and are never conflated:

| Marker | Meaning |
|---|---|
| `INVALID_INSTRUMENTATION_NOT_PASSIVE` | the initialisation reproduced, and the run still diverged — the observer is at fault |
| `INVALID_PREEXISTING_INITIALISATION_NONDETERMINISM` | the run diverged from a start that already differed, before a single episode ran |

`assert_reproducible_initialization` runs inside the preflight, **before** the frozen encoder
loads, and **refuses to start the run** rather than spending 56 minutes producing an artifact
that could not be compared to the original.

**What this preregistration does not do about it.** Seeding the integrator would change how
the organism is initialised. That is a scientific decision about the experiment, not a
property of the instrument, and it is explicitly outside the scope of an observational
diagnostic. It is recorded here for the decision to be taken deliberately.

### 8.2 On any invalidation, under either marker

The failed attempt is **preserved append-only**, exactly where it fell. Retention is **not**
interpreted. The run is **not** repeated with adjusted parameters. The discrepancy is
reported, with the marker naming its cause.

---

## 9. Interpretation boundaries

The schema supports the following later distinctions. **No case is classified today**, because
no measurement exists yet.

| Pattern | Permitted interpretation |
|---|---|
| Assigned target exists, but immediate prediction does not move toward it | Write / optimization bottleneck |
| Immediate prediction moves, then declines after later `STARVED` episodes | Interference or retention bottleneck |
| Value trace persists, but lived-action rank and margins do not improve | Value-to-action coupling bottleneck |
| Value trace persists and influences action ranking, but `FED` remains rare | Natural-exposure bottleneck |

Even after tomorrow's single deterministic run, **no population-level claim is available**. The
diagnostic can establish an internal causal mechanism *within that run*. It cannot establish
general foraging competence, and it does not become able to by being run once.

---

## 10. What this preregistration does not do

* It runs **no** probe, **no** training, **no** natural foraging episode and **no** encoder
  inference.
* It authorizes **no** formal campaign and mints **no** token; `authorize_formal` still raises
  for every input, before any token is examined.
* It resolves **neither** O7 **nor** O8.
* It changes **no** scientific parameter, schedule, reward, discount or policy.
* It creates **no** result artifact, **no** notebook and **no** closing report.
* It modifies, reinterprets or replaces **no** committed artifact, including the local probe
  and the credit audit it observes.

---

## 11. Amendment register

Preregistration is only meaningful if changes to it are visible. Every change to
`RETENTION_SPEC` after the first commit is recorded here with its reason.

### A1 — 2026-08-23, `e12e7c2c…` → `ded0a8bd…`

**What changed.** Two keys were added to `passivity_gate`:
`preexisting_divergence_marker` and `divergence_causes_are_never_conflated`.

**Why.** Building the instrument surfaced the initialisation non-determinism recorded in §8.1.
The specification as first written had exactly one failure marker, which would have forced a
pre-existing organism defect to be reported as an instrument failure. The amendment adds the
second marker so the artifact can name the true cause.

**What did not change.** No measurement, no population, no cadence, no landmark rule, no
numerical rule, no undefined-denominator rule, no output restriction. The write, retention,
action-coupling and episode-measurement sections are byte-identical to the first commit. The
amendment is about how a *failure* is labelled, not about what is measured.

**How it was caught.** By the test asserting that the live specification hash equals the value
this document records. It fired on the first run after the change, which is the behaviour the
test exists for.
