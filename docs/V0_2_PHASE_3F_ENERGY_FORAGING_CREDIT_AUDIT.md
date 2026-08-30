# V0.2 — Phase 3-F energy foraging: episodic food-credit propagation audit

**Date:** 2026-08-22 · **Audited probe:** `swm-p3f-0.3-energy-foraging-local-probe-v1`
**Branch tip audited:** `785b12c2f5f1ea51ddf8e80fb7ed671d7306a20c`
**Machine-readable companion:** `v0_2/experiments/phase_3f_energy_foraging_v1/credit_audit.json`
— SHA-256 `3d0c9a8f4de0a974ea0cf8429030b342a325a1578df56f2c5037191b5a4c729d`

---

## 1. Scope and non-intervention statement

This is a **forensic audit of already-committed evidence**. Nothing was run, inferred,
trained, regenerated or tuned.

* No probe rerun, no encoder inference, no simulation, no model evaluation.
* No source, configuration, protocol, test or manifest was modified.
* `gamma`, `R_FOOD`, the food schedule and the policy were not touched.
* No formal token, campaign, gate or notebook.
* Only two files are added: this document and `credit_audit.json`.

The question is narrow:

> In the thirteen naturally `FED` trajectories, was the terminal food pulse merely
> **assigned**, was it actually **absorbed** by the value function, and did any absorbed value
> reach **action selection**?

---

## 2. Provenance and verified hashes

Every identity was re-read and its content hash recomputed, not trusted from prose.

| Item | Value | Verified |
|---|---|---|
| Branch | `feat/phase-3f-hunger-driven-agent` | yes |
| Local tip = remote tip | `785b12c2f5f1ea51ddf8e80fb7ed671d7306a20c` | yes |
| Working tree | clean | yes |
| `origin/main` | `b6b4cf3…` "Phase 3-E closing record" | untouched |
| Formal campaign / Phase 3-F notebook | none | yes |
| Probe identity | `swm-p3f-0.3-energy-foraging-local-probe-v1` | matches |
| Settings SHA-256 | `5c4275b15f591d77843f4d7cd385e592d85c9c3a61e7ca995fafdf0ce9177c97` | live config recomputes to this |
| `run_result.json` | `c7e3da766ba889a5d50612e3e945990ddf24a251d4df08b70163912014d6e754` | recomputed |
| `food_schedule.json` | `704224d026ca346117f16d0af2be3adfd6b28ac4e7b6be93c367d805429ee480` | recomputed |

**Read in full:** the amendment, the energy-foraging protocol, the local-probe report, both
committed probe artifacts, and the source of episodic trajectory storage
(`phase3f_energy_credit.EpisodeBuffer`, `LivedTransition`), Monte Carlo target construction
(`monte_carlo_returns`), value loss and optimizer steps (`EpisodicValueLearner`), learned
action selection (`phase3f_energy_agent.score_candidates` / `select_candidate`), food reward
and terminal ordering (`phase3f_energy_body`), and probe reporting/serialization
(`phase3f_energy_run.run_local_probe`, `phase3f_artifacts`).

---

## 3. The audited population

| | Episodes | `FED` | `STARVED` | Transitions |
|---|---|---|---|---|
| Bootstrap (natural) | 15 | **4** | 11 | 2,360 |
| Learned | 32 | **9** | 23 | 4,726 |
| **Total training history** | **47** | **13** | **34** | **7,086** |

Excluded: the `random_walk_baseline` condition, the 16 frozen-evaluation episodes, the
engineering-smoke forced outcomes, and the hunger-diagnostic probes.

**Bootstrap trajectories do belong in this credit history — verified in source, not assumed.**
`run_local_probe` passes `learning=True` to every bootstrap episode of the learned condition,
and `run_foraging_episode` calls the same `agent.credit.learn_from_episode` on the same
`EpisodicValueLearner` instance. Bootstrap constrains *actions* (patrol only, no learned
direction); it does not withhold *learning*.

Five independent cross-checks confirm the population, all exact:

* `credit_summary.n_passes = 47`, `n_fed_passes = 13`, `n_starved_passes = 34`;
* `credit_summary.n_updates = 7086 = 2360 + 4726`, the total transition count;
* `mean_energy_at_contact` implied by the contact-time sums reproduces the recorded
  `0.51171875` (bootstrap) and `0.619357639` (learned) to within 1e-9;
* `mean_capped_time_to_food` implied by the same sums reproduces `157.333…` and `147.6875`;
* the four learned blocks' `FED` sums total exactly 310, the learned contact-time sum.

---

## 4. The credit formula, verified against the implementation

`seed_world/phase3f_energy_credit.py :: monte_carlo_returns`:

```python
if not fed:
    return [float(r_starved)] * total
return [float(gamma) ** (total - 1 - t) * float(r_food) for t in range(total)]
```

Prose and implementation agree exactly. Zero-based `t ∈ [0, T−1]`; terminal contact on
`T−1`; `gamma = 0.95`; `R_FOOD = 1.0`; the contacting transition receives exactly `1.0`;
`STARVED` receives `0.0` at every transition.

**Quartile index rule (documented, no interpolation):** `idx = floor(f · (T−1))` for
`f ∈ {0.25, 0.50, 0.75}`. Every reported index is a state the agent actually occupied.

**Determinacy.** The committed artifact stores **aggregates only** — there is no per-episode
record. Contact times were recovered as far as the artifact permits:

* **exactly (5 of 13):** the four bootstrap trajectories, pinned by three mutually consistent
  aggregates (`mean_ttf = 62.0`, `median = 29.5`, `mean_energy_at_contact = 0.51171875`); and
  the single block-3 learned trajectory, whose block contains exactly one `FED` with
  `mean_ttf = 42.0`;
* **as a group only (8 of 13):** learned blocks 0, 1 and 2. Their per-block sums are exact,
  but individual lengths are not recoverable — **4,608** integer assignments satisfy every
  recorded statistic simultaneously.

Every target value below is a **deterministic reconstruction** from the registered formula and
the recovered terminal time. None is an observed value; the probe recorded no targets.

---

## 5. The thirteen FED trajectories

### 5.1 Exactly determined (5 of 13)

| # | Phase | Blk | `T` | contact (0-based) | contact (1-based) | `E` before | `h` before | `E` after |
|---|---|---|---|---|---|---|---|---|
| 1 | bootstrap | — | 5 | 4 | 5 | 0.734375 | 0.265625 | 1.0 |
| 2 | bootstrap | — | 34 | 33 | 34 | 0.621094 | 0.378906 | 1.0 |
| 3 | bootstrap | — | 184 | 183 | 184 | 0.035156 | 0.964844 | 1.0 |
| 4 | bootstrap | — | 25 | 24 | 25 | 0.656250 | 0.343750 | 1.0 |
| 5 | learned | 3 | 42 | 41 | 42 | 0.589844 | 0.410156 | 1.0 |

Assigned targets along each trajectory (quartile indices in parentheses):

| # | `T` | first (t=0) | 25% | 50% | 75% | terminal | min | max | mean | median |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 5 | **0.814506** (1) | 0.857375 | 0.902500 | 0.950000 | 1.000 | 0.814506 | 1.0 | 0.904876 | 0.902500 |
| 2 | 34 | **0.184026** (8) | 0.277390 | 0.418120 | 0.630249 | 1.000 | 0.184026 | 1.0 | 0.485397 | 0.442913 |
| 3 | 184 | **0.000084** (45) | 0.000843 | 0.008924 | 0.094468 | 1.000 | 0.000084 | 1.0 | 0.108687 | 0.009394 |
| 4 | 25 | **0.291989** (6) | 0.397214 | 0.540360 | 0.735092 | 1.000 | 0.291989 | 1.0 | 0.578088 | 0.540360 |
| 5 | 42 | **0.122087** (10) | 0.203907 | 0.340562 | 0.568800 | 1.000 | 0.122087 | 1.0 | 0.420961 | 0.349807 |

Transitions carrying at least a given target, and the credit mass of each trajectory:

| # | `T` | ≥0.50 | ≥0.10 | ≥0.05 | ≥0.01 | frac ≥0.10 | Σ targets | L2 mass |
|---|---|---|---|---|---|---|---|---|
| 1 | 5 | 5 | 5 | 5 | 5 | 1.000 | 4.524 | 4.116 |
| 2 | 34 | 14 | 34 | 34 | 34 | 1.000 | 16.504 | 9.943 |
| 3 | 184 | 14 | 45 | 59 | 90 | 0.245 | 19.998 | 10.256 |
| 4 | 25 | 14 | 25 | 25 | 25 | 1.000 | 14.452 | 9.467 |
| 5 | 42 | 14 | 42 | 42 | 42 | 1.000 | 17.680 | 10.118 |

**No per-trajectory loss, update count or optimization metadata exists** for any of these; the
column is empty in the JSON companion because the probe preserved none (§8).

### 5.2 Group-determined only (8 of 13)

| Phase | Blk | episodes | `n_FED` | Σ contact times | mean `T` | individual `T` |
|---|---|---|---|---|---|---|
| learned | 0 | 0–7 | 2 | 172 | 86.0 | not recoverable |
| learned | 1 | 8–15 | 4 | 80 | 20.0 | not recoverable |
| learned | 2 | 16–23 | 2 | 16 | 8.0 | not recoverable |

Block 2's two trajectories are tightly bounded (each in `[1, 15]`, summing to 16) and therefore
carry near-maximal early credit; block 0's two are long (summing to 172) and carry little.

---

## 6. Aggregate FED-versus-STARVED target analysis

Bounds are over all **4,608** reconstructions consistent with the artifact. Where min = max the
quantity is exact regardless of which reconstruction is true.

| Quantity | Value | Exact? |
|---|---|---|
| Positive-target transitions (all 13 `FED`) | **558** | exact |
| Zero-target transitions (all 34 `STARVED`) | **6,528** (= 34 × 192) | exact |
| Total optimizer steps | **7,086** | exact, matches `n_updates` |
| Fraction of steps with a positive target | **7.87 %** | exact |
| Fraction of steps with target exactly `0.0` | **92.13 %** | exact |
| Σ of all assigned targets | 161.63 – 175.16 | range |
| L2 target mass | 99.96 – 109.77 | range |
| Transitions with target ≥ 0.50 | 142 – 156 | range |
| Transitions with target ≥ 0.10 | 319 – 337 | range |
| Transitions with target ≥ 0.05 | 347 – 379 | range |
| Transitions with target ≥ 0.01 | 409 – 464 | range |

**How much positive credit mathematically reached the *earliest* state of each bout:**

| First-transition target `γ^(T−1)` | Number of the 13 `FED` trajectories |
|---|---|
| below 0.10 | **2 – 3** |
| below 0.05 | **2 – 3** |
| below 0.01 | **1 – 2** |
| below 0.001 | **1 – 2** |

So **10 to 11 of the 13** `FED` trajectories assigned a first-transition target of **at least
0.10**, and the exactly-known ones are 0.815, 0.292, 0.184 and 0.122 — with a single extreme
outlier at 8.4 × 10⁻⁵ (the 184-transition bootstrap bout).

**Bootstrap versus learned split.** Bootstrap contributed 4 of 13 `FED` and 248 of the 558
positive-target transitions; the learned phase contributed 9 and 310.

**Do late `FED` trajectories contribute less early-state credit than early ones?** The
opposite, weakly: block-wise mean contact time falls 86 → 20 → 8 before rising to 42, so the
*later* learned `FED` bouts (blocks 1–2) were short and carried near-maximal early credit,
while the two earliest (block 0, mean 86) carried the least. Direction of travel favourable;
sample size (2, 4, 2, 1) far too small to mean anything.

---

## 7. Target-to-gradient audit

This section separates four things the report deliberately does not treat as interchangeable:
**target magnitude**, **loss contribution**, **gradient contribution** and **optimizer update**.

| Question | Finding |
|---|---|
| One backward pass per episode? | **One *sweep* per episode — but `T` separate `loss.backward()` calls.** |
| One optimizer step per episode or per transition? | **Per transition.** `zero_grad → backward → clip → step` runs inside the per-transition loop. |
| Are trajectory states accumulated into a batch? | **No.** Batch size 1; each transition is its own step. |
| Loss reduction | `0.5 * (predicted - target).pow(2).mean()` over a **single-element** tensor — a per-transition squared error, not a trajectory mean or sum. |
| Do long episodes get more effective weight? | **Yes.** A 192-transition `STARVED` bout produces 192 optimizer steps; a 5-transition `FED` bout produces 5. |
| Are `FED` and `STARVED` balanced or weighted? | **No.** No balancing, no weighting, no resampling. |
| Same loss path for bootstrap and learned? | **Yes**, identical `learn_from_episode`. |
| Which modules receive the food-pulse gradient? | **The value head only** (`AdamW(value.parameters())`). |
| Are the integrator and forward model updated by this? | **No** — by a *separate* loss, `binocular_loss` (prediction error), one step per transition, during the bout. |
| Optimizer / learning-rate lineage | Both paths `AdamW`, `lr = 1e-4` (0.1 × the offline base), `weight_decay = 1e-4` — unchanged from the registered lineage. |
| Gradient clipping | Yes, `clip_grad_norm_(…, 1.0)` on every step of both paths. |
| Targets detached? | **Yes** — built from a Python float, no graph. |
| Recurrent state detached between transitions? | **Yes** — `belief.detach()` both in the loop and in the stored `LivedTransition`. |
| Does the terminal pulse influence anything but the value head? | **No.** |

Three consequences worth stating plainly.

1. **Transition counts are not gradient weight.** With AdamW, per-parameter second-moment
   normalisation and per-step gradient clipping, the update magnitude is not proportional to
   the target. The 92.13 % / 7.87 % split describes *how many steps* pointed at zero, not how
   much the weights moved.
2. **The food pulse can only ever move `V_food`.** The belief `b_t` that `V_food` consumes is
   shaped exclusively by prediction error. Nothing in the perceptual or predictive pathway is
   ever told that food exists.
3. **Within a pass, updates are sequential in reverse order.** The terminal transition is
   evaluated first (a clean pre-update reading for that episode); every earlier transition is
   evaluated *after* the steps already taken for later ones. Any "pre-update prediction" one
   might hope to read off this pass is contaminated for all but the terminal state.

**Documentation-precision note.** The protocol's phrase "one bounded backward pass per
episode" means one *sweep*, not one gradient step. The implementation performs `T` backward
calls and `T` optimizer steps per episode, which the artifact reports faithfully
(`passes_per_episode: 1`, `n_updates: 7086`). The two statements are consistent but the prose
alone could be read as claiming a single gradient step. Recorded, not repaired.

---

## 8. Preserved evidence for actual value absorption

A key-by-key search of all 178 distinct keys in the committed artifact:

| Sought | Present? |
|---|---|
| Pre-update predicted value | **ABSENT** |
| Post-update predicted value | **ABSENT** |
| Per-transition prediction error | **ABSENT** |
| Per-episode loss | **ABSENT** |
| Gradient norms | **ABSENT** |
| Per-episode action-value margin | **ABSENT** |
| Selected action before / after a `FED` update | **ABSENT** |
| Optimizer-step diagnostics | **ABSENT** |
| Per-state deltas along a trajectory | **ABSENT** |
| Any per-episode record at all | **ABSENT** |

> **Actual credit absorption by the learned value function is not identifiable, trajectory by
> trajectory, from the preserved artifacts.**

The `BackwardPass` dataclass does carry `mean_abs_error`, `mean_value_before` and
`value_state_changed` per episode — but `EpisodicValueLearner.summary()` aggregates them, and
only the aggregate is serialized. The 47 per-pass records were discarded at write time.

### 8.1 What the one preserved learning scalar can bear

`credit_summary.mean_abs_error = 0.131963292`, defined as the mean over 47 passes of that
pass's mean `|G_t − v_t|`. Two hypotheses can be tested against it **without running anything**:

| Hypothesis | Predicted `mean_abs_error` | Observed |
|---|---|---|
| Value head outputs exactly `0` everywhere (nothing absorbed) | 0.15441 – 0.16344 | **0.13196** |
| Value head outputs the *best possible constant* `c` | 0.15938 – 0.16344 | **0.13196** |

The observed value lies **below both**. A constant value function — of any magnitude — cannot
reach 0.132, because the 34 `STARVED` passes each contribute `|c|` and swamp any gain on the 13
`FED` passes. The residual error is therefore **state-dependent** in a way that reduced error,
which is positive evidence that *something* was absorbed.

**Three limits on that inference, all binding.**

* It cannot localise the absorption. It says nothing about whether *early* states gained value;
  the reduction could sit entirely in the last few transitions before contact.
* It is confounded by the reverse-order sequential updating of §7. Within a `FED` pass the head
  takes steps toward that episode's own high terminal targets before earlier transitions are
  read, so part of the apparent state-dependence may be within-pass adaptation rather than
  durable learning.
* It is one scalar over 47 passes. It cannot show update direction at any particular state.

**The parameter hashes changed** (integrator `4a92cc6f→bb0115d3`, forward model
`af10d998→0f87c2bc`, value `54344885→0d8494b1`). That proves updates occurred. It does not
prove the food pulse was learned, that early states gained value, that relevant actions became
preferred, or that any update had the correct direction. No prediction was reconstructed from
any hash, and no uncommitted cache or checkpoint was opened.

---

## 9. Preserved evidence for behavioural coupling

Nothing in the artifact links any **particular** `FED` update to any subsequent behaviour. What
is preserved is block-level, and it cannot be attributed to the food pulse.

| Block | two-eye `n_FED` | mean time-to-food | collisions / transition | fallback |
|---|---|---|---|---|
| bootstrap (patrol) | 4 / 15 | 62.0 | 0.664 | 1.000 |
| 0 | 2 / 8 | 86.0 | 0.244 | 0.000 |
| 1 | 4 / 8 | 20.0 | 0.402 | 0.000 |
| 2 | 2 / 8 | 8.0 | 0.247 | 0.000 |
| 3 | 1 / 8 | 42.0 | 0.429 | 0.000 |
| baseline blocks 0–3 | 2, 1, 3, 1 | 27.5, 115.0, 58.0, 9.0 | 0.802, 0.701, 0.621, 0.734 | 1.000 |

The collision rate drops sharply once learned selection takes over (0.664 → 0.244–0.429) while
the baseline stays at 0.62–0.80. That is a real behavioural consequence of learned scoring —
**but the forward model and integrator are trained by prediction error alone**, so a
collision-rate change is exactly what one expects from a better world model and is not
evidence about food. The baseline's own block sequence (27.5 → 115.0 → 58.0 → 9.0) shows how
violently time-to-food wanders on 8-episode blocks when nothing is learning at all.

Two things are explicitly **not** used as evidence here:

* **The final hunger diagnostic.** It showed that changing hunger alters rankings and
  selections in the *final* model. It probed 8 samples of one end-state; it isolated the
  consequences of no particular `FED` episode.
* **The zero fallback rate.** It proves learned scores controlled action selection in 6,001
  events. It says nothing about whether those scores encoded useful foraging knowledge.

> Behavioural coupling to any specific `FED` update is **not identifiable** from the preserved
> artifacts.

---

## 10. Identifiability limits

1. Individual contact times for 8 of the 13 `FED` trajectories are not recoverable; 4,608
   assignments fit the record equally well.
2. No target, prediction, loss, gradient or margin was recorded per transition or per episode.
3. The single learning scalar mixes `FED` and `STARVED` passes and cannot be decomposed.
4. Reverse-order sequential updating contaminates every non-terminal in-pass prediction.
5. The value head's initial output scale is unknown, and measuring it would require inference,
   which this audit does not perform.
6. Weight-hash movement is a lower bound on "something changed" and nothing more.

---

## 11. Decision table

| Case | Evidence required | Status | Basis |
|---|---|---|---|
| **A** | Early-state assigned targets consistently negligible | **NOT SUPPORTED** | 10–11 of 13 `FED` trajectories assign a first-transition target ≥ 0.10; only 1–2 fall below 0.01. Discounting did **not** evaporate the pulse for this population. |
| **B** | Targets material, but recorded predictions do not move | **UNRESOLVED** | No pre/post predictions preserved. `mean_abs_error` rules out a zero and a constant value head, so absorption is not nil — but the magnitude, location and direction are unmeasured. |
| **C** | Predictions move, but action margins or choices do not | **UNRESOLVED** | No per-episode margins or selections preserved. |
| **D** | Credit and coupling work, but `FED` events extremely sparse | **PARTIALLY SUPPORTED** | The sparsity limb is exact: 7.87 % of optimizer steps carried a positive target, 92.13 % pointed at zero, and only 13 of 47 episodes fed. Its precondition is unverified because B and C are unresolved. |

No recommendation to change `R_FOOD`, `gamma`, the food schedule or the policy is made. This is
diagnosis.

---

## 12. Conclusion

Of the three hypotheses the audit was asked to separate:

**Hypothesis 2 — "the pulse existed but discounting made its credit negligible in earlier
states" — is not supported by the assigned credit.** In 10 to 11 of the 13 naturally `FED`
trajectories the very first lived state was assigned a target of at least 0.10, and in the
exactly-known cases 0.815, 0.292, 0.184 and 0.122. Between 319 and 337 transitions carried a
target of at least 0.10. The pulse was, arithmetically, delivered deep into these bouts.

**Hypothesis 1 — scarcity — is documented but not established as *the* bottleneck.** 13 of 47
episodes fed; 558 of 7,086 optimizer steps carried any positive target at all. That imbalance
is real and exact. Whether it is the binding constraint cannot be decided while B and C are
open.

**Hypothesis 3 — "useful value learning occurred but did not propagate into action selection"
— can be neither confirmed nor excluded.** The one preserved scalar shows the value head was
not constant and not zero, which is weak positive evidence of absorption; nothing preserved
shows where that absorption sat, whether it pointed the right way, or whether it changed a
single action choice.

The narrowest defensible statement:

> The terminal food pulse was **assigned** materially — including to early states — in most of
> the thirteen naturally `FED` trajectories. The preserved evidence is inconsistent with a
> value function that absorbed nothing, but it cannot show **where** that absorption sat,
> whether it reached early states, or whether any absorbed value influenced action selection.
> Absorption and behavioural coupling remain unidentified, not disproved.

This does not say the agent learned food-seeking, and it does not say the food signal failed.

---

## 13. What a future micro-probe would need to record

Instrumentation only — **not implemented and not executed here**. The minimum needed to close B
and C, adding observation fields and changing no scientific parameter:

1. **Pre-update predicted value along a `FED` trajectory** — `V_food(b_t, h_t)` at every `t`,
   captured **before** any step of that episode's pass.
2. **Post-update predicted value along the same frozen trajectory** — the identical stored
   beliefs re-evaluated after the pass completes.
3. **Per-state delta** — (2) − (1) at every `t`, which is exactly the "did early states gain
   value" measurement this audit cannot make.
4. **Action ranking and margin before and after the update**, at a fixed set of stored beliefs.
5. **Per-episode loss and gradient norm**, recorded per step or summarised per episode.
6. **Nothing else changes.** No parameter, no schedule, no reward, no discount, no policy —
   only additional recorded fields, so the resulting run stays comparable to this one.

Recording (1)–(3) alone would separate Case B from Case C, which is the single largest gap in
the present evidence.
