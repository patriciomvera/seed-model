# V0.2 — Phase 3-F: Bounded Food Memory, Local Comparative Probe

**Status:** `EXPLORATORY_DIAGNOSTIC_ONLY` · **Verdict:** `null` · **Acceptance threshold:** none
**Resolves:** neither **O7** nor **O8**. Authorizes no formal campaign.

**Condition:** `swm-p3f-0.3-energy-foraging-food-memory-probe-v1`, `attempt_000`
**Control:** `swm-p3f-0.3-energy-foraging-retention-probe-v1`, `attempt_001` (committed, untouched)
**Ran at:** `7943a2c` · **Analysis re-derived at:** `998a82b` (no organism re-run)
**Command:** `cd v0_2 && python tools/run_phase_3f_energy.py food-memory-probe --encoder real`
**Runtime:** 4788.3 s (79.8 min), real frozen DINOv2-small encoder, 2026-08-29 20:55:42Z → 22:15:46Z
**Runs:** one. No tuning, no retry, no seed change, no restart.

---

## 1. What was changed, and what was not

One learner. The agent keeps its latest **natural `FED`** trajectory in a one-episode memory,
and the value head is updated **once per episode** instead of once per transition. While a
memory exists, a `STARVED` episode's loss is `0.5·mean(current) + 0.5·mean(stored)`, replayed
at most once. Mechanism and rationale: [amendment F-M](V0_2_PHASE_3F_ENERGY_FORAGING_FOOD_MEMORY_AMENDMENT.md).

Everything else is the same code, not merely the same intent — the probe calls
`run_local_probe` itself with a different agent factory:

| | |
|---|---|
| Food schedule hash | `704224d0…` — **byte-identical** to the control's |
| `settings_sha256` | `5c4275b1…` — unchanged |
| Initial model hashes | `af10d998…` / `543448857138…` / `7dd79f0a…` — identical to the control's |
| Configuration acceptance gate | **0 mismatches** |
| Counts | bootstrap 4-min/32-cap, 32 learned, 16 evaluation — identical |
| Exploration | `ε = 0.20` learned, `0.0` evaluation — identical |
| Instrumentation | the same passive retention observer: **140 guarded calls, all passed**; 0 encoder calls, 0 renderer calls and 0 optimizer steps attributable to it |

Trajectories were not expected to match after learning begins, and did not: the memory changes
the value head and the value head scores the actions.

---

## 2. Population

| | Control | Food memory |
|---|---|---|
| Natural `FED` / `STARVED` | 10 / 37 | **10 / 37** |
| Training episodes | 47 | 47 |
| Lived transitions | 7 614 | 7 631 |
| Value optimizer steps | 7 614 | **47** (one per episode) |
| Memory writes / replays | — | 10 / 35 |
| `FED` trajectory lengths | 4, 5, 5, 9, 25, 34, 49, 67, 128, 184 | 5, 5, 7, 25, 26, 34, 53, 84, 104, 184 |

Ten natural feedings again, from a different lived trajectory. Bootstrap reproduced the
control's 15 episodes and 4 natural `FED` exactly, which is the pairing working: bootstrap
actions come from seeded patrol streams that no weight touches.

---

## 3. Immediate write — **not improved**

Criterion (the control's own): every lived state moved toward its target, **and** both MAE and
MSE fell over that trajectory's own update.

| | Control | Food memory |
|---|---|---|
| Write succeeded | **6 / 10** | **6 / 10** |
| Short bouts (`T ≤ 34`) | 6 / 6 | 6 / 6 |
| **Long bouts (`T > 34`)** | **0 / 4** | **0 / 4** |
| Long-bout lengths | 49, 67, 128, 184 | 53, 84, 104, 184 |
| Long: fraction moved toward target (mean) | 0.364 | 0.425 |
| Long: `Δ MAE` (mean) | **+0.0297** | **+0.0010** |
| Short: `Δ MAE` (mean) | −0.192 | −0.0102 |

**Long-bout writing did not improve by the registered criterion.** The harm shrank by roughly
an order of magnitude — the long-bout sweep no longer degrades the fit materially, `Δ MAE`
falling from +0.030 to +0.001 and the moved fraction rising from 0.36 to 0.43 — but it still
does not clear the bar, and the criterion was fixed before the run.

The magnitudes on **both** sides fell, because one atomic step replaces 51 (mean `FED`) or 192
(`STARVED`). Per-episode movement is now small in both directions. That is the mechanism, not
a surprise, and it is why the immediate-write stratum alone would misread this run.

---

## 4. Retention and interference — **improved, unambiguously**

| | Control | Food memory |
|---|---|---|
| Observations after `STARVED` that **decreased** the trace | **145 / 197** | **0 / 223** |
| Observations after `FED` that decreased the trace | 0 / 45 | 0 / 45 |
| After-`STARVED` change, median | **−0.0106** | **+0.0076** |
| Material writes ending **above** their own immediate write | **0 / 6** | **10 / 10** |
| Median fraction of write surviving | **8.8%** | **224%** |
| Retention ratio at end of learned training, median | 0.386 | 22.45 |

Not one observation in 223 following a `STARVED` episode reduced a stored food trace. Under
the control, 145 of 197 did. Every one of the ten material writes ended learned training
**higher** than the moment it was written; under the control, none of six did.

The `n / n` direction count is the load-bearing statement here. The ratio divides by the
immediate post-update trace, and one bank's write was −0.0018, producing a ratio of −159 from a
tiny movement. The median (224%) and the direction count (10/10) agree; excluding that unstable
bank the surviving fractions span 1.15× to 8.07×. The artifact reports both and never
substitutes one for the other.

**Food memory survived `STARVED` episodes.** The control's interference pattern is gone.

---

## 5. Value-head movement

| | Control | Food memory |
|---|---|---|
| `FED`: cumulative parameter Δ-norm | 7.106 | 0.119 |
| `FED`: mean steps/episode | 51.0 | **1.0** |
| `FED`: mean loss | 0.177 | 0.131 |
| `STARVED`: cumulative parameter Δ-norm | 6.584 | 0.424 |
| `STARVED`: mean steps/episode | 192.0 | **1.0** |
| `STARVED`: mean loss | 0.00036 | **0.0571** |
| `STARVED`: mean grad norm | 0.029 | **0.276** |

Under the control, 37 `STARVED` sweeps moved the head 6.584 — nearly as far as the 10 `FED`
sweeps' 7.106, and all of it toward zero. That is the erasure. Under the memory, a `STARVED`
episode carries a loss two orders of magnitude larger (0.057 vs 0.00036) and a gradient norm
nine times larger, because half of it is the remembered feeding rather than a trajectory whose
target is zero everywhere. The pull toward zero has a counterweight.

---

## 6. Action coupling — **did not emerge**

| | Control | Food memory | Chance |
|---|---|---|---|
| Lived-action **mean rank** | 8.209 | **8.409** | **8.0** |
| Lived-action median rank | 8.0 | 9.0 | 8.0 |
| Landmark re-scorings | 1 876 | 2 112 | — |
| First-place rate | 0.0768 | 0.0810 | 0.0667 |
| Top-action change rate (churn) | 0.595 | 0.569 | — |
| Top-two margin, median | 6.3e-05 | 1.4e-04 | — |
| Lived-minus-median score, median | +4.8e-06 | **−4.1e-06** | 0 |

**No action coupling emerged.** The action the agent actually took to reach food ranks at
chance among the 15 candidates — 8.409 against a chance level of 8.0, marginally *worse* than
the control's 8.209. The top-ranked candidate still flips between consecutive readings in 1 161
of 2 039 comparable re-scorings, which is churn rather than preference, and the top-two margin
is ~1e-4. The lived action's score sits fractionally *below* the median candidate.

This is now a **cleaner** negative than the control's. The control could not separate "value
present but uncoupled" from "value gone before it could couple", because the value did not
persist. Here the value **does** persist — 10/10 writes end above where they started, and the
end-of-training trace is roughly 22× the immediate write — and the actions are still at
chance. That limb is now reached, and it is negative.

---

## 7. Behaviour

| | Control | Food memory |
|---|---|---|
| Bootstrap | 15 episodes, 4 `FED`, `READY`, no cap raise, no forced resolution | identical |
| Learned feeding rate | 6/32 = 0.1875 | 6/32 = **0.1875** |
| Learned feeding by block | 1, 2, 2, 1 | 3, 0, 2, 1 |
| Learned mean capped time-to-food | 164.19 | 164.72 |
| Learned median time-to-food when fed | 29.0 | 39.5 |
| Learned collision rate / transition | 0.342 | 0.335 |
| Learned fallback rate | 0.00038 | **0.0** |
| **Frozen-evaluation `FED` rate** | 1/16 = 0.0625 | **2/16 = 0.125** |
| Evaluation mean capped time-to-food | 183.31 | 177.69 |
| Evaluation collision rate / transition | 0.280 | 0.365 |

The learned feeding rate is identical (6/32 both). Neither block series shows a trend: the
memory's 3-0-2-1 and the control's 1-2-2-1 are both consistent with no learning signal at
these counts. Frozen evaluation fed twice rather than once — one episode out of sixteen, which
at this sample size distinguishes nothing.

---

## 8. What this run supports

> **The bounded food memory improved the persistence of naturally acquired food value under
> the registered local probe, and failed to improve its behavioral use.**

Stated plainly, because §9 of the task anticipated exactly this case: **the memory persists and
the actions remain at chance.** That identifies the next problem — the path from a retained
value to a selected action — without invalidating the memory mechanism, which did what it was
built to do.

Three findings, in order of confidence:

1. **Interference is eliminated.** 0/223 vs 145/197 is not a marginal shift.
2. **Long-bout writing is not fixed.** 0/4 under both, though the damage shrank ~29×. The
   atomic update removed the *erasure* problem, not the *write* problem.
3. **Action coupling did not appear**, and now cannot be excused by the value having vanished.

### Not claimed

General food-seeking competence. Any population-level statement. Any claim about the historical
probe's organism. Any resolution of **O7** or **O8**. Any claim that the frozen-evaluation
2/16 vs 1/16 is a real difference. One deterministic run per condition, one seed, reduced
counts, no preregistered threshold, `verdict: null`.

---

## 9. Artifacts

Under
`v0_2/experiments/phase_3f_energy_foraging_v1/_food_memory_probe/swm-p3f-0.3-energy-foraging-food-memory-probe-v1/attempt_000/`.
All scalar-only and revalidated; no weights, tensors, latents, images, caches or machine
identifiers.

| File | SHA-256 |
|---|---|
| `retention_trace.json` | `5495f6bd8e4ad7512edaea18ab434d931fd0b9f8ffb26c386505882bf0afc358` |
| `food_memory_analysis.json` | `99f73f61aaa1626f5440c85b574fb5740ae3c1e418d5fb60bc7b7750ae254309` |
| `food_memory_manifest.json` | `3785922c5c673c029285faa5ead30ed348cad55244ca2f8afe2340ab71ea9259` |
| `run_result.json` | `07170092bc3b31838228b43a6c2ed8d2d8ac25f6b14557762434b7ab5a1c7b7f` |
| `food_schedule.json` | `704224d026ca346117f16d0af2be3adfd6b28ac4e7b6be93c367d805429ee480` |

### Control, untouched and revalidated

| File | SHA-256 |
|---|---|
| `retention_trace.json` | `fa6f9e811ed13b9b4ebd823f3747bd8fabce9fe61888cad7b2bdd28eac81e67c` |
| `retention_analysis.json` | `00929b0d55b85fdab6d4b9136ac6876bf584de2c6d94267c5e3d4e59c60b59c7` |
| `food_schedule.json` | `704224d026ca346117f16d0af2be3adfd6b28ac4e7b6be93c367d805429ee480` |

Both sides of every number above were derived by the **same** code. Before comparing anything,
that code re-derives the control's fifteen published headlines from the control's own committed
trace and refuses to proceed if any moves — 10/37 episodes, 6/10 writes, 0/4 long bouts, 8.8%
median survival, 145/197 decreases, mean rank 8.209488273. It reproduced all fifteen.

### Model state

Start `af10d998…` / `543448857138…` / `7dd79f0a…` (identical to the control's start).
End `2692a04b…` / `8064ec93…` / `cb4edd66…`. Weights changed; the evaluation copy was frozen.
Final memory: one 7-transition natural `FED` bout from learned episode 42, content
`91f109dc…`.
