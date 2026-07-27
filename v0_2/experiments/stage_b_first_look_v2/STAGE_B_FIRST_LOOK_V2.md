# Stage B — First Look v2 (finer validation cadence)

**Experiment id:** `stage_b_first_look_v2`  
**Parent:** `stage_b_first_look_v1` (frozen, unchanged)  
**Status:** `stage_b_status = complete_exploratory`  
**Run timestamp:** 2026-07-27T20:58:15.181879+00:00  
**Source commit:** `34ffa8c6056d54b1e8b670ec9b2f3329476101c3`  
**Freeze commit:** `814ae61ba44dcc993d6261e2a88da65355fd2acd`

v2 changes **only the validation schedule**. It answers where the validation minimum actually lies before and around step 1,000 — v1 validated every 1,000 steps, so step 1,000 was its first eligible checkpoint and was selected in 6/6 runs, leaving the minimum left-censored.

---

## 1. The question, answered

**Was step 1,000 the actual minimum on the finer grid?** **No** — the v2 selected checkpoint moved earlier in **6 of 6** runs.

**Where is the earliest observed minimum?** Selected steps span **500 – 700**; the earliest selected step across the six runs is **500**.

The minimum is **bracketed on both sides** for all runs: every selected step lies strictly inside the registered grid (earliest eligible step is 100).

**Did finer selection materially change the reported metrics?** Across the twelve condition × seed × layout units, `E_model` changed by -0.003103 to -0.000445 and PSS by +0.005690 to +0.043754. `E_copy` is model-independent and is unchanged in 12/12 units. Full tables in §6 and §7.

---

## 2. The registered validation schedule

| Segment | Steps | Count | Eligible for selection |
|---|---|---:|---|
| Untrained diagnostic | `0` | 1 | **No** |
| Fine early grid | `100, 200, …, 2000` (every 100) | 20 | Yes |
| Coarse tail | `3000, 4000, …, 20000` (every 1,000) | 18 | Yes |
| **Total** | | **39** | **38 eligible** |

- Checkpoint eligibility begins at step **100**; step 0 is diagnostic only and can never be selected.
- Selection rule: lowest equal-eye mean validation cosine distance; ties -> earliest step (v0.1 select_checkpoint semantics), unchanged from v1.
- Total training steps: **20,000** — unchanged from v1.
- Steps shared with v1 (the parity grid): **20** (`1000, 2000, …, 20000`).

**Plateau under a changed cadence.** The inherited v0.1 plateau rule counts *evaluations*, not steps, so it is cadence-dependent by construction: on the v2 grid its 20-evaluation minimum falls at step 2,000 rather than 20,000. Per protocol §5, stopping is therefore by the registered 20,000-step budget; the plateau function is applied to the v1-cadence subsequence (steps 1000…20000), which reproduces v1's determination exactly and sets `run_status`; and the full-grid plateau is reported below as a labelled diagnostic only.

---

## 3. Integrity and hashes

| Artifact | SHA-256 |
|---|---|
| v2 protocol (`docs/V0_2_STAGE_B_V2_PROTOCOL.md`) | `ad2131d139fa2b1c6a397359040c36b322ad07dd031d0cf135cff8329000cb75` |
| v2 authorization (provenance record) | `bbc628646360cce606d0d923d037fb74f708c85ddc8d2830271eb14d08d7e56c` |
| v2 experiment manifest (content) | `53f56c0e48ba2b2334978a0bf0c21b06eab8be2b3c593f9a8d7c0acf6ae699d9` |
| v1 experiment manifest (content, inherited) | `b195c7664bf183e71750b22d621ccafc76775999f9e0a4dac3121530c75456dc` |
| v1 split manifest (content, **reused**) | `0b97d24c10adc30c2142c626ec30800173e5fc1379ac7715e1a4a36cf4ba359b` |
| v1 metrics (file, comparison source) | `462b725d1d41471b891de8a47077348f415c8d153c9ff5b4162b7f765cb5a704` |
| Layout manifest (content) | `51cddac6d6a3f733776856d5b301350530b7782f5307560cd73aa8d699f17067` |
| Primary morphology manifest | `2746ea7a6f309124a12275f6633e74170973dc4854e6cd53335b09576278a366` |
| Duplicated morphology manifest | `33dae11d3a40de5f2ce07ec61c6f3a12705dd37de5997ecad219f4345b4ccd47` |
| Encoder manifest | `04817c73c6a36ddf97c831259c9b22237dfb173141def7b909975ebcd32a1bb1` |
| Encoder weights (`param_sha256`) | `00d67c46744d443a117fb5fd8ddbd2fef3b9430862a1b6ddb4f65bb5952409a4` |
| Perception-pipeline manifest | `afb923084213bc21ac9c9f0ce2d38d93004f7c9f546bb2cd018bcf5c1e907308` |
| Policy manifest | `93bd051730d5c67b180e163c18a2f53617ab05fc7ae294c8e808eaf4087db7ff` |
| `dataset_manifest.json` (file) | `cf260dc5c379b742b3c6335d7f4a97a00bcd254496a60a6068188e2480bff0b6` |
| `primary_payload.npz` (file) | `39313f4d00bbde48804e66761022081ec56cbe98eb0e39fa372dd14921e1bbb1` |
| `primary_provenance.json` (file) | `fdb19237f4d806368407c5893ab5867802da41c3c0820d305d2ea2b268b98b72` |
| `colocated_payload.npz` (file) | `9c0e8365a474ea628cd119753e64d024bda8ae30e4d0ef8c664e435c6b51898b` |
| `colocated_provenance.json` (file) | `a50a46fc301c2f267119313439f65421e237a5a8240e79e1df40ce168d841e8a` |

**Split (reused from v1, not recreated).** Train: `layout_003`, `layout_011`, `layout_001`, `layout_010`, `layout_004`, `layout_005`. Validation: `layout_008`, `layout_006`.

**Held-out (4, sealed):** `layout_000`, `layout_002`, `layout_007`, `layout_009`. Their IDs were read from the verified layout manifest **for exclusion only**. No held-out payload, latent, geometry, sidecar record, or encoded content was loaded, summarized, or evaluated. There is no Stage B test score.

- Held-out opened: **no**
- `datasets/discovery_small_v1/` byte-identical: **yes**
- `experiments/stage_b_first_look_v1/` byte-identical: **yes**

### Admissibility checks

| # | Check | Result |
|---|---|---|
| 1 | Corpus integrity — all hashes verify | PASS |
| 2 | Stage A immutability — no byte changed | PASS |
| 3 | Discovery-only use | PASS |
| 4 | Layout separation — disjoint and exhaustive | PASS |
| 5 | Held-out exclusion | PASS |
| 6 | Cross-arm pairing | PASS |
| 7 | Frozen encoder — stored latents only | PASS |
| 8 | Model-facing locality | PASS |
| 9 | Capacity match | PASS |
| 10 | Finite computation | PASS |
| 11 | Checkpoint integrity — selected step is on the grid | PASS |
| 12 | Reproducibility (v1 parity) | PASS |
| 13 | Same-seed initialization identical across arms | PASS |
| 14 | v2: validation ran exactly the registered schedule | PASS |
| 15 | v2: step 0 never selected (diagnostic only) | PASS |
| 16 | v2: shared-step parity with v1 | PASS |
| 17 | v2: inherited settings fingerprint unchanged | PASS |
| 18 | v2: all runs completed the 20,000-step budget | PASS |

---

## 4. Shared-step parity between v1 and v2

Extra validation calls must not alter training. Validation runs under `no_grad` in `eval()` mode, restores `train()` mode, consumes no randomness, and never touches the batch generator or optimizer. That is verified, not assumed:

| Condition | Seed | Shared steps | max abs Δ | Exact at all shared steps | Init hash | Batch order | Weights @ v1 step bit-identical |
|---|---|---:|---|---|---|---|---|
| primary binocular | 0 | 20 | 0.000e+00 | yes | match | match | yes |
| duplicated-channel capacity control | 0 | 20 | 0.000e+00 | yes | match | match | yes |
| primary binocular | 1 | 20 | 0.000e+00 | yes | match | match | yes |
| duplicated-channel capacity control | 1 | 20 | 0.000e+00 | yes | match | match | yes |
| primary binocular | 2 | 20 | 0.000e+00 | yes | match | match | yes |
| duplicated-channel capacity control | 2 | 20 | 0.000e+00 | yes | match | match | yes |

**Parity result: PASS** — all 6 runs. The weight check compares the SHA-256 of the v2 model state at step 1,000 against v1's committed checkpoint hash; since v1 selected step 1,000 in every run, this is a bit-level comparison of the weight trajectory, not just of a scalar metric.

---

## 5. Run status and per-run results

| Condition | Seed | Status | Stopping | Total steps | Selected step | Val. cosine @ selected | Untrained step-0 error | Plateau (v1 subgrid) | Plateau (full grid, diag.) | Wall-clock (s) |
|---|---|---|---|---|---|---|---|---|---|---|
| primary binocular | 0 | `ok` | `registered_step_budget_completed` | 20,000 | **600** | 0.032476 | 0.104161 | True | True | 462.3 |
| duplicated-channel capacity control | 0 | `ok` | `registered_step_budget_completed` | 20,000 | **600** | 0.028229 | 0.090750 | True | True | 452.3 |
| primary binocular | 1 | `ok` | `registered_step_budget_completed` | 20,000 | **700** | 0.032280 | 0.105825 | True | True | 450.5 |
| duplicated-channel capacity control | 1 | `ok` | `registered_step_budget_completed` | 20,000 | **600** | 0.027845 | 0.092275 | True | True | 450.4 |
| primary binocular | 2 | `ok` | `registered_step_budget_completed` | 20,000 | **700** | 0.032092 | 0.102630 | True | True | 444.6 |
| duplicated-channel capacity control | 2 | `ok` | `registered_step_budget_completed` | 20,000 | **500** | 0.028186 | 0.089147 | True | True | 451.6 |

Device: **cpu** (Intel64 Family 6 Model 140 Stepping 1, GenuineIntel, 4 torch threads). Total wall-clock: **2712.8 s**. Parameter count per model: **1,069,952**, identical across arms.

---

## 6. Learning curves

Complete machine-readable curves for every condition and seed are in `stage_b_v2_metrics.json` (`runs[].val_history`) and in `logs/`. The early segment is reproduced here because it is the object of this experiment.

**primary binocular, seed 0** — step 0 (untrained): 0.104161

| Step | 100 | 200 | 300 | 400 | 500 | 600 | 700 | 800 | 900 | 1000 | 1100 | 1200 | 1300 | 1400 | 1500 | 1600 | 1700 | 1800 | 1900 | 2000 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Val. cosine | 0.058217 | 0.039115 | 0.035120 | 0.032669 | 0.033867 | 0.032476 | 0.032741 | 0.032813 | 0.032923 | 0.033235 | 0.033698 | 0.034165 | 0.034702 | 0.034495 | 0.035119 | 0.035578 | 0.035472 | 0.035318 | 0.035903 | 0.036355 |

**duplicated-channel capacity control, seed 0** — step 0 (untrained): 0.090750

| Step | 100 | 200 | 300 | 400 | 500 | 600 | 700 | 800 | 900 | 1000 | 1100 | 1200 | 1300 | 1400 | 1500 | 1600 | 1700 | 1800 | 1900 | 2000 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Val. cosine | 0.049074 | 0.043845 | 0.029592 | 0.028758 | 0.028527 | 0.028229 | 0.028673 | 0.028867 | 0.029171 | 0.030556 | 0.030370 | 0.029926 | 0.031306 | 0.031042 | 0.031465 | 0.031170 | 0.032132 | 0.031144 | 0.031565 | 0.031733 |

**primary binocular, seed 1** — step 0 (untrained): 0.105825

| Step | 100 | 200 | 300 | 400 | 500 | 600 | 700 | 800 | 900 | 1000 | 1100 | 1200 | 1300 | 1400 | 1500 | 1600 | 1700 | 1800 | 1900 | 2000 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Val. cosine | 0.061576 | 0.039668 | 0.035158 | 0.032860 | 0.032851 | 0.032502 | 0.032280 | 0.033257 | 0.033660 | 0.033317 | 0.033677 | 0.033798 | 0.033757 | 0.034922 | 0.034849 | 0.034673 | 0.035728 | 0.035232 | 0.035821 | 0.035422 |

**duplicated-channel capacity control, seed 1** — step 0 (untrained): 0.092275

| Step | 100 | 200 | 300 | 400 | 500 | 600 | 700 | 800 | 900 | 1000 | 1100 | 1200 | 1300 | 1400 | 1500 | 1600 | 1700 | 1800 | 1900 | 2000 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Val. cosine | 0.049601 | 0.044215 | 0.035117 | 0.028492 | 0.029880 | 0.027845 | 0.028782 | 0.029264 | 0.029610 | 0.030033 | 0.030340 | 0.029764 | 0.031397 | 0.031264 | 0.032017 | 0.031329 | 0.031402 | 0.030887 | 0.031026 | 0.032386 |

**primary binocular, seed 2** — step 0 (untrained): 0.102630

| Step | 100 | 200 | 300 | 400 | 500 | 600 | 700 | 800 | 900 | 1000 | 1100 | 1200 | 1300 | 1400 | 1500 | 1600 | 1700 | 1800 | 1900 | 2000 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Val. cosine | 0.060155 | 0.040179 | 0.035035 | 0.033744 | 0.032580 | 0.032471 | 0.032092 | 0.032393 | 0.033154 | 0.033277 | 0.032729 | 0.033494 | 0.033772 | 0.034328 | 0.034439 | 0.034844 | 0.034719 | 0.034876 | 0.035334 | 0.035512 |

**duplicated-channel capacity control, seed 2** — step 0 (untrained): 0.089147

| Step | 100 | 200 | 300 | 400 | 500 | 600 | 700 | 800 | 900 | 1000 | 1100 | 1200 | 1300 | 1400 | 1500 | 1600 | 1700 | 1800 | 1900 | 2000 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Val. cosine | 0.048655 | 0.046332 | 0.036660 | 0.029742 | 0.028186 | 0.029886 | 0.028474 | 0.030019 | 0.029532 | 0.030304 | 0.031657 | 0.030157 | 0.031042 | 0.031738 | 0.030882 | 0.031352 | 0.030881 | 0.031362 | 0.030479 | 0.031106 |

Tail values (steps 3,000–20,000) are in the machine-readable artifacts.

---

## 7. Validation measurements at the v2-selected checkpoints

Each unit is one (condition × seed × validation layout). Raw numerators and denominators accompany every normalized metric.

| Condition | Seed | Layout | n | `E_model` | `E_copy` | PSS | `E_shuffle` | ADI | MSE | MSE L | MSE R |
|---|---|---|---|---|---|---|---|---|---|---|---|
| primary binocular | 0 | `layout_008` | 400 | 0.035434 | 0.075251 | 0.529120 | 0.083282 | 0.574529 | 0.378681 | 0.366047 | 0.391316 |
| primary binocular | 0 | `layout_006` | 400 | 0.029518 | 0.078200 | 0.622530 | 0.083621 | 0.647001 | 0.305204 | 0.227479 | 0.382929 |
| duplicated-channel capacity control | 0 | `layout_008` | 400 | 0.031268 | 0.070920 | 0.559104 | 0.069286 | 0.548708 | 0.331364 | 0.331261 | 0.331466 |
| duplicated-channel capacity control | 0 | `layout_006` | 400 | 0.025189 | 0.054655 | 0.539134 | 0.052780 | 0.522758 | 0.258247 | 0.258513 | 0.257980 |
| primary binocular | 1 | `layout_008` | 400 | 0.035626 | 0.075251 | 0.526568 | 0.085233 | 0.582018 | 0.382253 | 0.369505 | 0.395001 |
| primary binocular | 1 | `layout_006` | 400 | 0.028935 | 0.078200 | 0.629990 | 0.082595 | 0.649676 | 0.301568 | 0.229166 | 0.373971 |
| duplicated-channel capacity control | 1 | `layout_008` | 400 | 0.031251 | 0.070920 | 0.559343 | 0.069016 | 0.547184 | 0.329262 | 0.328752 | 0.329773 |
| duplicated-channel capacity control | 1 | `layout_006` | 400 | 0.024439 | 0.054655 | 0.552860 | 0.059604 | 0.589987 | 0.251437 | 0.251273 | 0.251602 |
| primary binocular | 2 | `layout_008` | 400 | 0.035385 | 0.075251 | 0.529770 | 0.083220 | 0.574803 | 0.378883 | 0.369760 | 0.388006 |
| primary binocular | 2 | `layout_006` | 400 | 0.028800 | 0.078200 | 0.631716 | 0.086233 | 0.666024 | 0.300426 | 0.216156 | 0.384695 |
| duplicated-channel capacity control | 2 | `layout_008` | 400 | 0.031218 | 0.070920 | 0.559816 | 0.075963 | 0.589036 | 0.330558 | 0.330445 | 0.330671 |
| duplicated-channel capacity control | 2 | `layout_006` | 400 | 0.025154 | 0.054655 | 0.539766 | 0.058784 | 0.572092 | 0.259109 | 0.259235 | 0.258984 |

`PSS = 1 − E_model/E_copy` and `ADI = 1 − E_model/E_shuffle`; both numerator and denominator are tabulated above, so no ratio is read without its denominator.

### Equal-weight descriptive aggregates

| Condition | `E_model` | `E_copy` | PSS | PSS min | PSS max | `E_shuffle` | ADI | MSE |
|---|---|---|---|---|---|---|---|---|
| primary binocular | 0.032283 | 0.076725 | 0.578283 | 0.526568 | 0.631716 | 0.084031 | 0.615675 | 0.341169 |
| duplicated-channel capacity control | 0.028087 | 0.062788 | 0.551670 | 0.539134 | 0.559816 | 0.064239 | 0.561628 | 0.293330 |

### Paired primary-minus-duplicated contrasts

| Seed | Layout | `ΔE_model` | `ΔPSS` | `ΔADI` | `E_copy` primary | `E_copy` duplicated |
|---|---|---|---|---|---|---|
| 0 | `layout_006` | 0.004330 | 0.083396 | 0.124243 | 0.078200 | 0.054655 |
| 0 | `layout_008` | 0.004166 | -0.029984 | 0.025821 | 0.075251 | 0.070920 |
| 1 | `layout_006` | 0.004496 | 0.077131 | 0.059689 | 0.078200 | 0.054655 |
| 1 | `layout_008` | 0.004375 | -0.032775 | 0.034834 | 0.075251 | 0.070920 |
| 2 | `layout_006` | 0.003646 | 0.091951 | 0.093932 | 0.078200 | 0.054655 |
| 2 | `layout_008` | 0.004167 | -0.030046 | -0.014234 | 0.075251 | 0.070920 |

Mean `ΔE_model` = 0.004196; mean `ΔPSS` = 0.026612. The primary arm had the lower error in **0 of 6** paired units. The arms do not share a copy-last denominator, so `ΔE_model` and `ΔPSS` need not agree in sign; neither is read without the other. No significance threshold is applied, no p-value is computed, transitions are not treated as independent replicates, and no verdict is issued.

---

## 8. Direct v1 / v2 comparison

### Checkpoint comparison

| Condition | Seed | v1 step | v2 step | Moved earlier | v1 val. cosine | v2 val. cosine | Improvement |
|---|---|---|---|---|---|---|---|
| primary binocular | 0 | 1,000 | **600** | yes | 0.033235 | 0.032476 | 0.000758 |
| duplicated-channel capacity control | 0 | 1,000 | **600** | yes | 0.030556 | 0.028229 | 0.002327 |
| primary binocular | 1 | 1,000 | **700** | yes | 0.033317 | 0.032280 | 0.001037 |
| duplicated-channel capacity control | 1 | 1,000 | **600** | yes | 0.030033 | 0.027845 | 0.002188 |
| primary binocular | 2 | 1,000 | **700** | yes | 0.033277 | 0.032092 | 0.001184 |
| duplicated-channel capacity control | 2 | 1,000 | **500** | yes | 0.030304 | 0.028186 | 0.002118 |

### Metric comparison, per unit

| Condition | Seed | Layout | v1 `E_model` | v2 `E_model` | `ΔE_model` | `E_copy` (unchanged) | v1 PSS | v2 PSS | `ΔPSS` | v1 ADI | v2 ADI |
|---|---|---|---|---|---|---|---|---|---|---|---|
| primary binocular | 0 | `layout_008` | 0.036506 | 0.035434 | -0.001072 | 0.075251 | 0.514875 | 0.529120 | 0.014245 | 0.581919 | 0.574529 |
| primary binocular | 0 | `layout_006` | 0.029963 | 0.029518 | -0.000445 | 0.078200 | 0.616840 | 0.622530 | 0.005690 | 0.659805 | 0.647001 |
| duplicated-channel capacity control | 0 | `layout_008` | 0.034371 | 0.031268 | -0.003103 | 0.070920 | 0.515350 | 0.559104 | 0.043754 | 0.544697 | 0.548708 |
| duplicated-channel capacity control | 0 | `layout_006` | 0.026740 | 0.025189 | -0.001551 | 0.054655 | 0.510751 | 0.539134 | 0.028383 | 0.519115 | 0.522758 |
| primary binocular | 1 | `layout_008` | 0.036570 | 0.035626 | -0.000944 | 0.075251 | 0.514024 | 0.526568 | 0.012544 | 0.579753 | 0.582018 |
| primary binocular | 1 | `layout_006` | 0.030064 | 0.028935 | -0.001130 | 0.078200 | 0.615546 | 0.629990 | 0.014445 | 0.650574 | 0.649676 |
| duplicated-channel capacity control | 1 | `layout_008` | 0.033315 | 0.031251 | -0.002064 | 0.070920 | 0.530243 | 0.559343 | 0.029100 | 0.548319 | 0.547184 |
| duplicated-channel capacity control | 1 | `layout_006` | 0.026751 | 0.024439 | -0.002312 | 0.054655 | 0.510554 | 0.552860 | 0.042305 | 0.580800 | 0.589987 |
| primary binocular | 2 | `layout_008` | 0.036749 | 0.035385 | -0.001364 | 0.075251 | 0.511649 | 0.529770 | 0.018121 | 0.561179 | 0.574803 |
| primary binocular | 2 | `layout_006` | 0.029805 | 0.028800 | -0.001005 | 0.078200 | 0.618863 | 0.631716 | 0.012853 | 0.656553 | 0.666024 |
| duplicated-channel capacity control | 2 | `layout_008` | 0.034245 | 0.031218 | -0.003027 | 0.070920 | 0.517134 | 0.559816 | 0.042682 | 0.577676 | 0.589036 |
| duplicated-channel capacity control | 2 | `layout_006` | 0.026363 | 0.025154 | -0.001209 | 0.054655 | 0.517641 | 0.539766 | 0.022125 | 0.555716 | 0.572092 |

`E_copy` is a property of the corpus, not of the model, and is therefore identical in v1 and v2 by construction — it is shown to keep every PSS ratio readable with its denominator.

---

## 9. Interpretation limits

v2 describes **early optimization behaviour** and **how checkpoint localization affects the v1 descriptive metrics**. Nothing more.

It does **not** declare either morphology superior; does not attribute any difference to binocular disparity, parallax, separation, panorama, or any other single mechanism; adds no p-values and treats no transitions as independent replicates; changes no split and adds no cross-validation, layouts, or held-out access; tunes no architecture, loss, learning rate, optimizer, batch size, or training duration; introduces no new baseline or morphology configuration; and proposes no further experiment.

The primary-versus-duplicated contrast remains what it was in v1: the full tested binocular morphology package against a capacity-matched duplicated input, bundling five differences and isolating no single mechanism. Every non-claim in contract §12 is inherited without exception. As in contract §0.1, Stage B is an engineering milestone: v2 passes no Phase 2 self-gate and runs no Phase 3 screen.

---

## 10. Boundary

> Stage B v2 refines only the observation cadence of the v1 first look. It neither
> selects the next morphology nor authorizes held-out evaluation, and it does not
> propose a further experiment. The next experimental contract will be chosen only
> after human review of this report.

