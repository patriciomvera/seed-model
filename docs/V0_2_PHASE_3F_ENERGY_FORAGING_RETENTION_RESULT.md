# V0.2 — Phase 3-F energy foraging: food-memory retention result

**Date:** 2026-08-23 · **Identity:** `swm-p3f-0.3-energy-foraging-retention-probe-v1`
**Diagnostic specification SHA-256:**
`d190a9879a193b67d0e0939243db46a125e15cd6563f8eb8fb1fb75edbd30c90`
**Source Git SHA:** `5fca44dd0180d2c9f7b54f5929fc9f05aeab5b8e`
**Trace SHA-256:** `fa6f9e811ed13b9b4ebd823f3747bd8fabce9fe61888cad7b2bdd28eac81e67c`
**Analysis SHA-256:** `00929b0d55b85fdab6d4b9136ac6876bf584de2c6d94267c5e3d4e59c60b59c7`
**Preregistration:**
[`V0_2_PHASE_3F_ENERGY_FORAGING_RETENTION_PROBE.md`](V0_2_PHASE_3F_ENERGY_FORAGING_RETENTION_PROBE.md)

> **`EXPLORATORY_DIAGNOSTIC_ONLY`, `verdict: null`.** One deterministic run, one seed, ten
> naturally `FED` trajectories, no preregistered threshold. It describes an internal causal
> mechanism **within this run**. It establishes no population-level claim, no foraging
> competence, and it resolves neither **O7** nor **O8**.

---

## 1. What ran

```bash
cd v0_2
python tools/run_phase_3f_energy.py retention-probe --encoder real
```

Runtime **3,987.4 s = 66.5 min**. Real frozen DINOv2-small encoder. The configuration gate
passed with **0 mismatches**: same food-schedule hash `704224d0…`, same settings hash
`5c4275b1…`, same protocol version, data namespace, run shape, condition set, parameter
counts, and **0 consolidation calls**. The regenerated `food_schedule.json` is byte-identical
to the committed original — all 64,484 bytes.

**This is a different realized organism from the historical local probe**, under an identical
configuration. Since the integrator is now seeded from the registered `model_seed` rather than
ambient RNG, the historical draw no longer exists and was not reconstructed. Nothing here
reinterprets or replaces the original probe.

### 1.1 Passivity held

| | |
|---|---|
| Guarded observer calls | **140**, all passed |
| Parameters, buffers, optimizer state, gradients, module modes, all three RNG streams | byte-identical across every observation |
| Optimizer steps vs lived transitions | **7,614 = 7,614** — no bank was ever replayed |
| Observer optimizer steps | **0** |
| Encoder calls attributable to retention | **0** |
| Renderer calls attributable to retention | **0** |

### 1.2 The population this organism produced

| | This run | Historical probe (context only) |
|---|---|---|
| Two-eye training episodes | **47** | 47 |
| Naturally `FED` | **10** | 13 |
| `STARVED` | **37** | 34 |
| Transitions = value updates | **7,614** | 7,086 |
| Positive-target transitions | **510** (6.70 %) | 558 (7.87 %) |

Bootstrap reached `READY` after **15 episodes with 4 natural `FED`**, at contact times
**5, 34, 184, 25** — identical to the historical probe. That is the pairing working rather
than a coincidence: bootstrap actions are non-directional patrol drawn from seeded streams no
model weight touches, so an identical food schedule produces an identical bootstrap even
though the organism differs. The learned phase is where this organism diverges, feeding at
**49, 128, 67, 4, 9, 5**.

Ten natural feeding events rather than thirteen is **the result of this run**, accepted and
analysed as it stands. No seed was selected, no parameter adjusted, no outcome forced.

---

## 2. Was the food experience written immediately?

**Yes on six of ten trajectories, and no on the other four. The split is by trajectory
length, not by phase.**

| | Short bouts `T ≤ 34` (n = 6) | Long bouts `T > 34` (n = 4) |
|---|---|---|
| Lengths | 4, 5, 5, 9, 25, 34 | 49, 67, 128, 184 |
| States moving **toward** their target | **100 % in every bout** | 26.6 – 41.3 % (mean 36.4 %) |
| Δ MAE | **−0.192**, fell in **6/6** | **+0.030**, fell in **0/4** |
| Δ target-weighted trace | **+0.209**, rose in **6/6** | **−0.029**, rose in **0/4** |
| Δ early-half trace | **+0.197**, rose in **6/6** | **−0.049**, rose in **0/4** |

On a short bout the write is unambiguous: every single lived state moved toward its assigned
target, both error measures fell, and the early half of the trajectory — the part the credit
audit could say nothing about — gained value along with the rest.

On a long bout the sweep made the fit **worse**. This is the measurement the audit's Case B
was waiting for, and it does not resolve the same way for every trajectory.

**Interpretation, labelled as such and not established here.** With `γ = 0.95`, a 184-step
bout assigns a target below `0.05` to roughly its first 125 transitions. The sweep runs in
reverse taking one AdamW step per transition, so a handful of high-target steps near contact
are followed by more than a hundred near-zero-target steps over beliefs that are similar
along one trajectory. The plausible reading is that a long bout overwrites its own terminal
signal inside its own backward pass. This run measures the outcome, not the mechanism.

---

## 3. Did the trace survive later episodes, and did `STARVED` weaken it?

**It did not survive, and the erosion tracks the intervening outcome cleanly.**

| Intervening episode | Observations | Mean Δ trace | Median Δ | Decreased |
|---|---|---|---|---|
| `FED` | 45 | **+0.1122** | +0.0728 | **0 / 45** |
| `STARVED` | 197 | **−0.0314** | −0.0106 | **145 / 197** |

**Not one observation following a `FED` episode decreased a stored trace.** A clear majority
following a `STARVED` episode decreased it. The two distributions do not overlap in sign at
the median.

The six trajectories with a material positive write decayed as follows:

| Bank | `T` | pre-update | post-update | end of training | share of the write kept |
|---|---|---|---|---|---|
| 0 | 5 | −0.0057 | 0.1478 | 0.0531 | 35.9 % |
| 1 | 34 | −0.0805 | 0.1742 | 0.0189 | 10.8 % |
| 3 | 25 | 0.0422 | **0.4969** | 0.0103 | **2.1 %** |
| 7 | 4 | 0.0180 | 0.1116 | −0.0156 | −14.0 % |
| 8 | 9 | −0.0001 | 0.2120 | 0.0145 | 6.9 % |
| 9 | 5 | 0.0274 | 0.1106 | 0.0253 | 22.8 % |

**Median share of the immediate write still present at the end of learned training: 8.8 %.**
The largest single write in the run — bank 3, from `0.042` to `0.497` — retained `0.010`,
about one fiftieth.

**Why `STARVED` sweeps are able to do this, in the run's own numbers.** Step count is not
gradient weight, and here the two happen to land in the same place:

| | Episodes | Steps each | Mean ‖ΔW‖ each | **Cumulative ‖ΔW‖** |
|---|---|---|---|---|
| `FED` | 10 | 51.0 | 0.711 | **7.106** |
| `STARVED` | 37 | 192.0 | 0.178 | **6.584** |

A `FED` sweep moves the value head about four times as far as a `STARVED` sweep, and produces
mean gradient norms roughly thirty times larger. But there are 3.7× as many `STARVED` sweeps,
so their **cumulative** pull on the value head is 6.58 against 7.11 — comparable in magnitude,
and every unit of it points at zero.

---

## 4. Did lived actions improve in rank or margin, and did retained value reach selection?

**No, at any stage.**

| | Value |
|---|---|
| Landmark re-scorings | 1,876 |
| Top-ranked candidate changed between consecutive readings | **1,075 / 1,736 = 61.9 %** |
| Lived-action rank (1 = best of 15) | mean **8.209**, median **8.0** |
| Chance rank | **8.0** |
| Lived action ranked first | 7.7 % (chance 6.7 %) |
| Top-two margin | median **6.3 × 10⁻⁵**, max 4.3 × 10⁻³ |
| Lived-action score minus median candidate | median **+4.8 × 10⁻⁶** |

The value head's changes **do** reorder the candidate set — the top-ranked action flips
between consecutive readings in nearly two thirds of re-scorings. But that reordering is
churn, not preference: the action the agent actually took on its way to food sits at chance
rank throughout, and the margins separating candidates stay near `10⁻⁴`.

*(The end-of-training reading records zero top-action changes only because it is taken
immediately after the final per-episode reading with no intervening update. It is not
evidence of convergence, and is not read as such.)*

---

## 5. Classification

**`write followed by interference`.**

The write is demonstrated, not inferred: on six of ten trajectories every lived state moved
toward its assigned target and both error measures fell. It is then eroded, with a clean
signature — no observation after a `FED` episode ever decreased a trace, a clear majority
after a `STARVED` episode did, and the median material write kept under a tenth of its
magnitude by the end of learned training.

Two findings sit beside that classification and are not folded into it:

* **The write failed outright on all four long trajectories** (`T > 34`) — a length-dependent
  bottleneck inside the episode's *own* backward sweep, before any later episode could
  interfere. A run whose feeding events were all short would not have shown this.
* **No action coupling was detectable at any stage.** Because the value did not durably
  persist, this run **cannot separate** "value present but uncoupled" from "value gone before
  it could couple". The `retained value without action coupling` limb is therefore not
  reached — not refuted, unreached.

### What is not claimed

No general food-seeking competence. No population-level statement. Nothing about the
historical probe's organism, which is a different draw. No resolution of **O7** or **O8**, and
no acceptance threshold exists to test any of this against. One deterministic run, one seed,
ten naturally `FED` trajectories.

The narrowest defensible statement:

> In this run, a naturally `FED` experience was written into the value function immediately
> and completely on short bouts, not at all on long ones; the writes that did occur were
> systematically eroded by subsequent `STARVED` episodes and retained under a tenth of their
> magnitude by the end of learned training; and at no point did the lived food-reaching action
> rise above chance rank among the fifteen candidates.

---

## 6. Artifacts

All under
`v0_2/experiments/phase_3f_energy_foraging_v1/_retention_probe/swm-p3f-0.3-energy-foraging-retention-probe-v1/`:

| Path | SHA-256 (content) |
|---|---|
| `attempt_001/retention_trace.json` | `fa6f9e811ed13b9b4ebd823f3747bd8fabce9fe61888cad7b2bdd28eac81e67c` |
| `attempt_001/retention_analysis.json` | `00929b0d55b85fdab6d4b9136ac6876bf584de2c6d94267c5e3d4e59c60b59c7` |
| `attempt_001/run_result.json` | the observed probe's own result, in its own directory |
| `attempt_001/food_schedule.json` | `704224d026ca346117f16d0af2be3adfd6b28ac4e7b6be93c367d805429ee480` |

Scalars and identifiers only. No latent, hidden state, image, encoder output, weight,
optimizer state, checkpoint, gradient, machine identifier or cache was serialized;
`assert_scalar_only` walks the record before it is written and refuses any tensor or array.

`attempt_000` is an **externally interrupted** execution preserved append-only, holding only a
food schedule and a status note. It produced no result and is interpreted for nothing; see its
own `ATTEMPT_STATUS.md`. Nothing in this run overwrote it.

The original local probe and the credit audit are **unchanged**.
