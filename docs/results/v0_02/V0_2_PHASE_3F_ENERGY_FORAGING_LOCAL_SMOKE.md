# V0.2 — Phase 3-F energy foraging: local engineering smoke and runtime projection

**Date:** 2026-08-22 · **Protocol:** `swm-p3f-0.3-energy-foraging-exploratory` ·
**Settings SHA-256:** `5c4275b15f591d77843f4d7cd385e592d85c9c3a61e7ca995fafdf0ce9177c97`

> **NON-SCIENTIFIC.** Everything in this document is engineering plumbing and arithmetic. The
> smoke used **forced outcome fixtures** and proves only that the machinery executes; it is
> not evidence of learned food seeking, of any control comparison, or of the effect of any
> design decision. No campaign, exposure guard, training run or notebook was created or run.

---

## 1. What ran, and what did not

| | Status |
|---|---|
| Engineering smoke (`smoke --encoder real`) | **ran**, passed |
| Bounded natural local probe (`local-probe`) | **not started** — projected 65–71 min against the 45-minute ceiling (§4) |
| Exposure guard, training, formal job, campaign | **not run**, and the last two are mechanically impossible |
| Colab notebook | **not created** |

---

## 2. Local machine

Generic description only; no host, user or device identifiers are recorded.

| Item | Value |
|---|---|
| CPU | 8 logical cores, x86-64 (mobile-class quad-core with SMT) |
| RAM | 15.7 GiB total, ~2.7 GiB available at benchmark time |
| GPU / CUDA | **none available** — `torch.cuda.is_available() = False`, `device_count = 0` |
| PyTorch | 2.12.0+cpu, 4 threads |
| Encoder weights | `facebook/dinov2-small` present in the local HF cache; the Stage A hash guard passed at load |
| Free disk (repository volume) | ~115 GiB |

The whole run is therefore **CPU-only**, which is what dominates every projection below.

---

## 3. Measured rates

Measured through the real frozen encoder on the full 192-transition energy contract, not
extrapolated from a micro-benchmark.

| Path | Rate | What it includes |
|---|---|---|
| Single eye image | **104 ms** | render + frozen DINOv2-small CLS encode |
| Learned bout, per transition | **281 ms** | 2 encodes, integrator, 15-candidate scoring over effective actions, predictor update |
| Bootstrap bout, per transition | **268 ms** | 2 encodes, integrator, patrol action, predictor update (no candidate scoring) |
| Random-walk baseline, per transition | **0.5 ms** | physics only — the baseline needs no latents and makes no encoder calls |
| Encoder load | ~9 s | once per process |

Peak resident memory was essentially flat across a full bout (available RAM moved by less than
0.1 GiB), so these workloads are compute-bound, not memory-bound.

---

## 4. Runtime and memory projections

Registered counts × measured rates. Upper bounds: a bout that feeds terminates early, so
realized totals sit below these by an amount no registry can predict.

| Shape | Projection | Peak memory |
|---|---|---|
| **Engineering smoke** | **19 s measured** (30 s projected) | < 1 GiB above the loaded encoder |
| **Local natural probe** (4 / 32 / 32 / 16, one paired seed) | **70.9 min max**, ~64.8 min expected | < 1 GiB |
| **One learned job** (128 bootstrap + 256 learned + 128 eval) | **7.6 h max** | < 1 GiB |
| **One baseline job** | **49 s** | negligible |
| **Full proposed campaign** (12 learned + 4 baseline jobs) | **≈ 91 h ≈ 3.8 days** CPU-serial | < 1 GiB per process |

The probe breakdown: bootstrap 27.4 min + learned phase 28.8 min + evaluation 14.4 min, plus a
negligible baseline arm.

### 4.1 Why the probe was not started

The task authorizes the bounded natural probe **only if** its projected runtime is at most 45
minutes on the detected hardware. It projects at **65–71 minutes** — between 1.4× and 1.6× the
ceiling — so it was not started, and the engineering smoke is where this stopped.

The expected figure allows for early termination at the per-episode feeding rate of roughly
`0.125` observed under this contract in a small unregistered patrol sample. That rate is
**not** a measurement of the revised design's exposure; it comes from one layout and it is used
here only to shrink a runtime estimate, never as evidence about the world.

Two structural reasons the probe is slow, both worth recording because they will not improve
by tuning:

* **no GPU.** The frozen encoder runs on CPU at ~9.6 images/s, and a bout needs 386 encodes;
* **starvation runs long.** Under the energy contract a bout that does not feed runs the full
  192 transitions by construction, and most bouts do not feed, so the mean bout length sits
  near the maximum rather than near the median time-to-contact.

### 4.2 The exact command for a later local or Colab run

```bash
cd v0_2
python tools/run_phase_3f_energy.py local-probe --encoder real
```

Its output goes to `v0_2/experiments/phase_3f_energy_foraging_v1/_local_probe/` under the
separate identity `swm-p3f-0.3-energy-foraging-local-probe-v1`, and its reduced 4/32/32/16
counts never modify the proposed formal 16/128/256/128 configuration.

---

## 5. Engineering-smoke results

`run_result.json` — SHA-256 `49b4eda50902364deedac555518c30c2e876f5309c4b4a66847bca81b8bda930`,
wall time **18.87 s**, real frozen encoder.

Fixture: start energy `0.046875` = `12 × 1/256`, so the derived horizon is exactly **12**
transitions and the bout genuinely starves rather than being declared starved.

| Condition | forced `FED` | forced `STARVED` | backward targets | checkpoint reload | weights changed |
|---|---|---|---|---|---|
| `hunger_two_eye_integrated` | FED at T=5 | STARVED at T=12 | `1.0` / `0.0` | reproduces hashes | yes |
| `hunger_single_eye_integrated` | FED at T=5 | STARVED at T=12 | `1.0` / `0.0` | reproduces hashes | yes |
| `hunger_two_eye_stateless_capacity_matched` | FED at T=5 | STARVED at T=12 | `1.0` / `0.0` | reproduces hashes | yes |
| `random_walk_baseline` | FED at T=5 | STARVED at T=12 | — (learns nothing) | — | — |

What the smoke exercised, per condition:

* the exact causal ordering, with `updates_at_prediction == [0, 1, …, n−1]` and
  `value_updated_only_after_terminal_event`;
* energy-scaled action application — every recorded decision carries a nominal and an effective
  action and a translation scale in `[0, 1]`;
* one successful backward Monte Carlo pass with terminal target exactly `R_FOOD = 1.0`;
* one failed pass with every target `0.0`;
* passive checkpoint serialization **and** reload, verified against the recorded state hashes,
  with the live agent provably unmodified;
* the hunger diagnostic, marked `EXPLORATORY_DIAGNOSTIC_ONLY` with `verdict: null`;
* the formal-authorization refusal — `formal_campaign_authorizable: false`, blocked by
  `["O7", "O8"]`;
* `consolidation_calls: 0`.

Forced fixtures are marked `ENGINEERING_ONLY_FORCED_OUTCOME` on every episode record, and
`assert_not_in_formal_index` refuses the whole record from any formal index.

### 5.1 What the smoke does **not** show

The hunger diagnostic reported selection-change rates of `0.00`, `0.17` and `0.33` across the
three learned conditions. **These numbers mean nothing.** They come from six probe samples on
weights that saw two forced fixture episodes, they have no threshold (open decision O8), and
the smoke's own record carries `claimable_as_learned_foraging: false`. They are reproduced here
only so that the artifact and this document cannot disagree.

---

## 6. Committed artifacts

| File | SHA-256 |
|---|---|
| `settings.json` | `5c4275b15f591d77843f4d7cd385e592d85c9c3a61e7ca995fafdf0ce9177c97` |
| `energy_manifest.json` | `1470f3822fb9ff3132ee82cdcef2b631ad1e7912d1a86ec1a028bfa2b12a1412` |
| `credit_manifest.json` | `e79b5bc05d45640dd8a173e3d681bc95ade8eaad3c949e46282fe422c9b56a51` |
| `checkpoint_manifest.json` | `5cb54f795bc43bd4065d04b8222faf79043f5ef0df64e76b74f559d07921e2b6` |
| `bootstrap_manifest.json` | `bafccb9b54d25ff79cf0994c8a8817143ddb96d8876e436d2ec17332d51aa83f` |
| `diagnostic_manifest.json` | `07b2f036579cde30fdd1d4c46d86cb3966018a5cc708cfd157f94108d093b973` |
| `campaign_draft.json` | `e932ef0be1b190be4f101e59b1a6b99268d20957d5f9d83c5b6cd9182fbba935` |
| `workload.json` | `bf988ca7be075cb6c93cc52f8e010e92c1c7c53172864eb8d3d9818e9d0a7fd4` |
| `_smoke/settings_5c4275b15f59/run_result.json` | `49b4eda50902364deedac555518c30c2e876f5309c4b4a66847bca81b8bda930` |

Checkpoint binaries are **not** committed — they are regenerable engineering byproducts, and the
identities and state hashes that prove what they contain are in the smoke record. The
`campaign_draft.json` carries `authorized: false` and `blocked_by: ["O7", "O8"]`; the
`workload.json` carries `authorizes_formal_campaign: false` and reports consolidation as an
explicit **zero**.

---

## 7. Standing blockers

| Open decision | Effect |
|---|---|
| **O7** — formal success thresholds | formal authorization impossible |
| **O8** — causal hunger-probe acceptance threshold | formal authorization impossible |

`authorize_formal` raises for every input — `None`, `""`, the historical confirmation token and
an arbitrary string were all probed and refused — and the check runs before the token is
examined. No token is minted and the CLI has no `--token` flag.
