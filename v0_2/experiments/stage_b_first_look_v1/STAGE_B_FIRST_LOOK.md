# Stage B — First Look (v0.2 minimal binocular predictor)

**Experiment id:** `stage_b_first_look_v1`  
**Status:** `stage_b_status = complete_exploratory`  
**Run timestamp:** 2026-07-27T19:07:21.149713+00:00  
**Source commit (implementation):** `a476b4c91eb1862450c197b2c4d7a3057fa71f8e`  
**Freeze commit:** `a5dc76498d4c3309160f6b66a7310e9b65050bf3`

Stage B is a **first-look exploratory run**. It is not a confirmatory test, not a morphology-selection experiment, and not an opening of the v0.2 held-out set.

---

## A. Integrity

### Verified source hashes

| Artifact | SHA-256 |
|---|---|
| Stage B contract (`docs/V0_2_STAGE_B_CONTRACT.md`) | `409eb15442694013633417146826af617508528ae3f55e3c0bf175c0c72dfe6b` |
| `stage_b_split_manifest.json` (content) | `0b97d24c10adc30c2142c626ec30800173e5fc1379ac7715e1a4a36cf4ba359b` |
| `stage_b_experiment_manifest.json` (content) | `b195c7664bf183e71750b22d621ccafc76775999f9e0a4dac3121530c75456dc` |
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

Morphology, encoder, perception-pipeline, and policy hashes were **re-derived** from the authoritative configuration and compared, not read back from the artifact.

### Discovery split (frozen before any metric)

- Algorithm: `stage_b_discovery_split_v1` — `sha256("stage_b_discovery_split_v1|" + layout_id)` ascending; first 6 → train, final 2 → validation.
- **Train (6):** `layout_003`, `layout_011`, `layout_001`, `layout_010`, `layout_004`, `layout_005`
- **Validation (2):** `layout_008`, `layout_006`
- **Held-out (4, sealed):** `layout_000`, `layout_002`, `layout_007`, `layout_009`
- The same split is used by both conditions and all three seeds.

### Held-out firewall

The four held-out layout IDs were read from the verified layout manifest **for exclusion only**. No held-out transition, payload row, sidecar record, or geometry was loaded, encoded, summarized, or evaluated. There is no Stage B test score.

- Held-out opened: **no**
- `datasets/discovery_small_v1/` byte-identical: **yes**

### Cross-arm pairing

- Pairing key: `(layout_id, trajectory_id, step_index)` — 3200 one-to-one matched transitions per arm.
- Actions identical across arms: yes. Canonical order identical across arms: yes.
- Stored actions lie inside the frozen normalization support (turn ∈ [-0.348766, 0.349056] rad, forward ∈ [0.200231, 0.599941]): **True**.

### Admissibility checks (contract §9)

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
| 11 | Checkpoint integrity | PASS |
| 12 | Reproducibility | PASS |
| 13 | Same-seed initialization identical across arms | PASS |

Reproducibility re-ran `primary/seed0`: split reproduced (True), batch order reproduced (True), initialization reproduced (True), checkpoint step reproduced (True), checkpoint hash reproduced (True), validation-error |Δ| = 0.000e+00 (tolerance 1.0e-12).

---

## B. Training

### Inherited architecture and hyperparameters

Every value below was read from the **final executable v0.1 code**, not from a narrative document.

| Setting | Value | v0.1 source |
|---|---|---|
| Model | `ResidualActionForwardModel`, latent width adapted 384 → 768 | `predictor.py:ResidualActionForwardModel` |
| Action encoder | Linear(2,32) GELU Linear(32,32) GELU | `predictor.py` |
| Trunk | Linear(768+32,512) GELU LayerNorm Linear(512,512) GELU LayerNorm Linear(512,768) | `predictor.py` |
| Residual convention | `ẑ_next = z_t + Δ` | `predictor.py:forward` |
| Action preprocessing | turn/`TURN_SUPPORT`; forward `[0.2,0.6] → [-1,1]` | `predictor.py:normalize_action` |
| Optimizer | AdamW | `train_predictor.py:train_one_seed` |
| Learning rate | 1e-3 (constant; no scheduler) | `predictor_config.LEARNING_RATE` |
| Weight decay | 1e-4 | `predictor_config.WEIGHT_DECAY` |
| Batch size | 256 (`randint` with replacement) | `predictor_config.BATCH_SIZE` |
| Gradient clipping | 1.0 | `predictor_config.GRAD_CLIP_NORM` |
| Max budget | 100,000 steps | `predictor_config.MAX_OPTIMIZER_STEPS` |
| Validation cadence | every 1,000 steps | `predictor_config.VALIDATION_INTERVAL_STEPS` |
| Plateau rule | ≥20 evals, then no eval in the last 10 improves ≥1% on best-prior | `predictor.is_plateaued` |
| Checkpoint rule | lowest validation cosine error; ties → earliest | `predictor.select_checkpoint` |
| Dropout | none | v0.1 defines none |

### Loss and error definitions

Executable v0.1 **trains on a composite** and **reports/selects on cosine alone**. Stage B preserves that distinction exactly:

- **Training loss** = equal-eye mean of the complete v0.1 composite:  
  `L = ½[(cos(L̂,L) + 0.10·MSE(L̂,L)) + (cos(R̂,R) + 0.10·MSE(R̂,R))]`  
  (`predictor.py:predictor_loss`, `predictor_config.LOSS_MSE_WEIGHT = 0.10`)
- **Checkpoint selection and plateau metric** = equal-eye mean validation **cosine** error only (`train_predictor.py:_val_cosine_error`).
- **`E_model`, `E_copy`, `E_shuffle`, PSS, ADI** = cosine family, per eye then equal-eye mean.
- **Secondary** = per-eye and equal-eye mean latent MSE.

Metric formulas, preserved from executable v0.1:

- `PSS = 1 − E_model / E_copy`  (`predictor.py:pss`)
- `ADI = 1 − E_model / E_shuffle`  (`predictor.py:adi`)

**v0.1 comparability.** PSS and ADI are numerically comparable to v0.1 **at the metric-definition level** — identical formulas and identical cosine error family, adapted only by an equal-weight mean over the two eyes. They are **not** a controlled scientific comparison: the corpus, layouts, morphology, per-eye aperture, and split all differ. Scores must not be read across versions as an effect.

### Capacity

- primary binocular: **1,069,952 parameters**
- duplicated-channel capacity control: **1,069,952 parameters**
- Identical parameter count across arms: **yes**
- Identical initialization for each same-seed arm pair: **yes**

### Untrained residual diagnostic

The inherited initialization does **not** place the residual head near zero: the final trunk layer uses PyTorch's default `Linear` initialization, so `Δ ≠ 0` at step 0 and the untrained model does **not** begin at copy-last. The measured starting point is recorded below as a diagnostic only — it is not a gate and not a metric.

| Condition | Seed | Untrained val. cosine error | mean \|Δ\| at init | mean \|z_t\| |
|---|---|---|---|---|
| primary binocular | 0 | 0.104161 | 0.476939 | 1.979692 |
| duplicated-channel capacity control | 0 | 0.090750 | 0.480041 | 1.930179 |
| primary binocular | 1 | 0.105825 | 0.485635 | 1.979692 |
| duplicated-channel capacity control | 1 | 0.092275 | 0.487105 | 1.930179 |
| primary binocular | 2 | 0.102630 | 0.426292 | 1.979692 |
| duplicated-channel capacity control | 2 | 0.089147 | 0.420497 | 1.930179 |

### Run status and stopping

| Condition | Seed | Status | Stopping reason | Total steps | Best ckpt step | Best val. cosine | Wall-clock (s) | Checkpoint SHA-256 |
|---|---|---|---|---|---|---|---|---|
| primary binocular | 0 | `ok` | `plateau_rule_satisfied` | 20,000 | 1,000 | 0.033235 | 469.0 | `52665143af592614…` |
| duplicated-channel capacity control | 0 | `ok` | `plateau_rule_satisfied` | 20,000 | 1,000 | 0.030556 | 436.0 | `c47549e8211af6ca…` |
| primary binocular | 1 | `ok` | `plateau_rule_satisfied` | 20,000 | 1,000 | 0.033317 | 438.1 | `f79f2880c4e94706…` |
| duplicated-channel capacity control | 1 | `ok` | `plateau_rule_satisfied` | 20,000 | 1,000 | 0.030033 | 432.0 | `ace749a29e3e332d…` |
| primary binocular | 2 | `ok` | `plateau_rule_satisfied` | 20,000 | 1,000 | 0.033277 | 433.5 | `b119aed52da67b41…` |
| duplicated-channel capacity control | 2 | `ok` | `plateau_rule_satisfied` | 20,000 | 1,000 | 0.030304 | 435.1 | `9473662bde8f115a…` |

Device: **cpu** (Intel64 Family 6 Model 140 Stepping 1, GenuineIntel, 4 torch threads). Total wall-clock: **3151.3 s**.

### Learning curves (validation cosine error by optimizer step)

- **primary binocular, seed 0** (20 evals) — 1000:0.0332, 2000:0.0364, 3000:0.0374, 4000:0.0380, 5000:0.0386, 6000:0.0389, 7000:0.0390, 8000:0.0389, 9000:0.0388, 10000:0.0398, 11000:0.0401, 12000:0.0398, 13000:0.0400, 14000:0.0400, 15000:0.0401, 16000:0.0402, 17000:0.0408, 18000:0.0412, 19000:0.0411, 20000:0.0408
- **duplicated-channel capacity control, seed 0** (20 evals) — 1000:0.0306, 2000:0.0317, 3000:0.0325, 4000:0.0322, 5000:0.0330, 6000:0.0328, 7000:0.0332, 8000:0.0323, 9000:0.0330, 10000:0.0329, 11000:0.0334, 12000:0.0333, 13000:0.0338, 14000:0.0339, 15000:0.0335, 16000:0.0348, 17000:0.0349, 18000:0.0347, 19000:0.0346, 20000:0.0348
- **primary binocular, seed 1** (20 evals) — 1000:0.0333, 2000:0.0354, 3000:0.0374, 4000:0.0373, 5000:0.0376, 6000:0.0382, 7000:0.0388, 8000:0.0385, 9000:0.0384, 10000:0.0389, 11000:0.0388, 12000:0.0389, 13000:0.0390, 14000:0.0394, 15000:0.0392, 16000:0.0396, 17000:0.0401, 18000:0.0395, 19000:0.0399, 20000:0.0399
- **duplicated-channel capacity control, seed 1** (20 evals) — 1000:0.0300, 2000:0.0324, 3000:0.0316, 4000:0.0316, 5000:0.0316, 6000:0.0324, 7000:0.0326, 8000:0.0330, 9000:0.0320, 10000:0.0325, 11000:0.0328, 12000:0.0329, 13000:0.0328, 14000:0.0338, 15000:0.0338, 16000:0.0327, 17000:0.0340, 18000:0.0337, 19000:0.0336, 20000:0.0344
- **primary binocular, seed 2** (20 evals) — 1000:0.0333, 2000:0.0355, 3000:0.0369, 4000:0.0374, 5000:0.0376, 6000:0.0381, 7000:0.0390, 8000:0.0385, 9000:0.0386, 10000:0.0390, 11000:0.0393, 12000:0.0391, 13000:0.0392, 14000:0.0394, 15000:0.0395, 16000:0.0400, 17000:0.0400, 18000:0.0404, 19000:0.0404, 20000:0.0403
- **duplicated-channel capacity control, seed 2** (20 evals) — 1000:0.0303, 2000:0.0311, 3000:0.0318, 4000:0.0322, 5000:0.0321, 6000:0.0333, 7000:0.0325, 8000:0.0332, 9000:0.0321, 10000:0.0329, 11000:0.0329, 12000:0.0330, 13000:0.0333, 14000:0.0340, 15000:0.0338, 16000:0.0344, 17000:0.0337, 18000:0.0352, 19000:0.0355, 20000:0.0357

Full curves, per-step training losses, and the action-shuffle permutation records are in `logs/` and `stage_b_metrics.json`.

---

## C. Validation measurements

All measurements are descriptive and discovery-only, on the two unseen discovery-validation layouts. Each unit below is one (condition × seed × validation layout).

### Full condition × seed × layout table

| Condition | Seed | Layout | n | `E_model` | `E_copy` | PSS | `E_shuffle` | ADI | MSE |
|---|---|---|---|---|---|---|---|---|---|
| primary binocular | 0 | `layout_008` | 400 | 0.036506 | 0.075251 | 0.514875 | 0.087318 | 0.581919 | 0.391946 |
| primary binocular | 0 | `layout_006` | 400 | 0.029963 | 0.078200 | 0.616840 | 0.088077 | 0.659805 | 0.313647 |
| duplicated-channel capacity control | 0 | `layout_008` | 400 | 0.034371 | 0.070920 | 0.515350 | 0.075491 | 0.544697 | 0.365812 |
| duplicated-channel capacity control | 0 | `layout_006` | 400 | 0.026740 | 0.054655 | 0.510751 | 0.055606 | 0.519115 | 0.275220 |
| primary binocular | 1 | `layout_008` | 400 | 0.036570 | 0.075251 | 0.514024 | 0.087020 | 0.579753 | 0.395334 |
| primary binocular | 1 | `layout_006` | 400 | 0.030064 | 0.078200 | 0.615546 | 0.086040 | 0.650574 | 0.315341 |
| duplicated-channel capacity control | 1 | `layout_008` | 400 | 0.033315 | 0.070920 | 0.530243 | 0.073758 | 0.548319 | 0.353458 |
| duplicated-channel capacity control | 1 | `layout_006` | 400 | 0.026751 | 0.054655 | 0.510554 | 0.063814 | 0.580800 | 0.276996 |
| primary binocular | 2 | `layout_008` | 400 | 0.036749 | 0.075251 | 0.511649 | 0.083744 | 0.561179 | 0.393325 |
| primary binocular | 2 | `layout_006` | 400 | 0.029805 | 0.078200 | 0.618863 | 0.086782 | 0.656553 | 0.310892 |
| duplicated-channel capacity control | 2 | `layout_008` | 400 | 0.034245 | 0.070920 | 0.517134 | 0.081087 | 0.577676 | 0.365363 |
| duplicated-channel capacity control | 2 | `layout_006` | 400 | 0.026363 | 0.054655 | 0.517641 | 0.059339 | 0.555716 | 0.271529 |

Per-eye values (`E_model_left/right`, `E_copy_left/right`, `E_shuffle_left/right`, `MSE_left/right`) are in `stage_b_metrics.json`.

### Raw PSS denominators (copy-last), per layout

`E_copy` depends only on the corpus, not on the model or seed.

| Condition | Layout | `E_copy` | `E_copy_left` | `E_copy_right` |
|---|---|---|---|---|
| primary binocular | `layout_008` | 0.075251 | 0.062083 | 0.088418 |
| primary binocular | `layout_006` | 0.078200 | 0.060596 | 0.095805 |
| duplicated-channel capacity control | `layout_008` | 0.070920 | 0.070920 | 0.070920 |
| duplicated-channel capacity control | `layout_006` | 0.054655 | 0.054655 | 0.054655 |

### Equal-weight descriptive aggregates

Per seed, aggregated with equal weight across the two validation layouts:

| Condition | Seed | `E_model` | `E_copy` | PSS | `E_shuffle` | ADI | MSE |
|---|---|---|---|---|---|---|---|
| primary binocular | 0 | 0.033235 | 0.076725 | 0.565858 | 0.087697 | 0.620862 | 0.352796 |
| primary binocular | 1 | 0.033317 | 0.076725 | 0.564785 | 0.086530 | 0.615163 | 0.355338 |
| primary binocular | 2 | 0.033277 | 0.076725 | 0.565256 | 0.085263 | 0.608866 | 0.352109 |
| duplicated-channel capacity control | 0 | 0.030556 | 0.062788 | 0.513051 | 0.065549 | 0.531906 | 0.320516 |
| duplicated-channel capacity control | 1 | 0.030033 | 0.062788 | 0.520399 | 0.068786 | 0.564559 | 0.315227 |
| duplicated-channel capacity control | 2 | 0.030304 | 0.062788 | 0.517387 | 0.070213 | 0.566696 | 0.318446 |

Overall, equal weight across seeds and layouts, with the observed range across the six seed × layout units:

| Condition | `E_model` | `E_copy` | PSS | PSS min | PSS max | PSS range | ADI | ADI min | ADI max |
|---|---|---|---|---|---|---|---|---|---|
| primary binocular | 0.033276 | 0.076725 | 0.565299 | 0.511649 | 0.618863 | 0.107214 | 0.614964 | 0.561179 | 0.659805 |
| duplicated-channel capacity control | 0.030298 | 0.062788 | 0.516946 | 0.510554 | 0.530243 | 0.019689 | 0.554387 | 0.519115 | 0.580800 |

### Paired primary-minus-duplicated contrasts

The arms are paired on layouts, poses, actions, and sampling times, so each row is a matched difference.

| Seed | Layout | `ΔE_model` | `ΔPSS` | `ΔADI` | `E_copy` primary | `E_copy` duplicated |
|---|---|---|---|---|---|---|
| 0 | `layout_006` | 0.003223 | 0.106089 | 0.140690 | 0.078200 | 0.054655 |
| 0 | `layout_008` | 0.002134 | -0.000475 | 0.037222 | 0.075251 | 0.070920 |
| 1 | `layout_006` | 0.003314 | 0.104991 | 0.069774 | 0.078200 | 0.054655 |
| 1 | `layout_008` | 0.003255 | -0.016219 | 0.031434 | 0.075251 | 0.070920 |
| 2 | `layout_006` | 0.003442 | 0.101222 | 0.100838 | 0.078200 | 0.054655 |
| 2 | `layout_008` | 0.002504 | -0.005485 | -0.016497 | 0.075251 | 0.070920 |

Mean `ΔE_model` = 0.002979; mean `ΔPSS` = 0.048354; mean `ΔADI` = 0.060577. The primary arm had the lower error in **0 of 6** paired units.

A PSS difference is not interpreted without its denominator; the raw `E_copy` values are given above and in the table.

---

## D. Interpretation

Only what this protocol licenses:

- **primary binocular** — mean `E_model` = 0.033276 against copy-last `E_copy` = 0.076725 (below copy-last), giving mean PSS = 0.565299 (range 0.511649 to 0.618863 across the six units; PSS > 0 in 6/6).
- **duplicated-channel capacity control** — mean `E_model` = 0.030298 against copy-last `E_copy` = 0.062788 (below copy-last), giving mean PSS = 0.516946 (range 0.510554 to 0.530243 across the six units; PSS > 0 in 6/6).
- **Action information, primary binocular** — error with the correct action is lower than with deterministically permuted actions (0.033276 vs 0.086497), mean ADI = 0.614964 (range 0.561179 to 0.659805; ADI > 0 in 6/6).
- **Action information, duplicated-channel capacity control** — error with the correct action is lower than with deterministically permuted actions (0.030298 vs 0.068183), mean ADI = 0.554387 (range 0.519115 to 0.580800; ADI > 0 in 6/6).
- **Arm difference under this fixed protocol** — mean paired `ΔE_model` (primary − duplicated) = 0.002979 and mean `ΔPSS` = 0.048354; the primary arm had lower error in 0 of 6 paired units. No significance threshold is applied and no verdict is issued.
- **The two arms do not share a copy-last denominator** — mean `E_copy` is 0.076725 for the primary arm and 0.062788 for the duplicated arm, so the same corpus is intrinsically less copy-predictable through the primary morphology. `ΔE_model` and `ΔPSS` therefore need not agree in sign, and here they do not: raw error favours the duplicated arm in 6/6 units while `ΔPSS` is positive in 3/6. Neither number is interpreted without the other; per-layout denominators are tabulated above.
- **Checkpoint selection fell on the earliest validation evaluation in 6/6 runs** — every run's lowest equal-eye mean validation cosine error occurred at step 1,000, the first evaluation, after which validation error did not improve through 20,000 steps, when the inherited plateau rule stopped training. Under this fixed protocol the reported numbers are therefore those of a very early checkpoint, not of a long-optimized model. This is recorded as an observation about the run, not as a result about morphology, and no frozen choice was changed in response to it.
- **Variability** — observed PSS range across the two validation layouts and three seeds is 0.019689 to 0.107214 within a condition. With two validation layouts and three seeds this is an exploratory stability observation, not an uncertainty estimate; the transitions are not independent replicates.

**What the primary-versus-duplicated contrast is.** It compares the *full tested binocular morphology package* against a *capacity-matched duplicated input*. It bundles five differences — lateral separation and parallax, eye-axis orientation, effective panorama (180° vs 120°), inter-channel diversity, and longitudinal eye-origin position. It **isolates no single binocular mechanism**: not parallax, not separation, not panorama, not disparity. Channel count, ordering, per-channel dimensionality, total input dimensionality, architecture, parameter count, and training budget are held constant across the two arms.

**Explicit non-claims (contract §12).** Stage B does not establish that two eyes are better than one, that interocular separation caused any observed difference, that the model learned metric depth or disparity, that the primary morphology is optimal, that any alternative configuration would improve the result, that discovery performance generalizes to the four sealed held-out layouts, that v0.2's self/world individuation claim is supported, or that a Phase 2 self-gate or Phase 3 screen has passed.

**Engineering Stages ≠ scientific Phases.** Stage B is an engineering and artifact milestone. It is the present exploratory predictor milestone within the initial v0.2 characterization; it does not by itself pass a Phase 2 self-gate or any Phase 3 screen. The two vocabularies do not map one-to-one (see contract §0.1).

---

## E. Boundary

> Stage B provides the first exploratory predictor evidence for the fixed v0.2 two-eye
> substrate. It neither selects the next morphology nor authorizes held-out evaluation.
> The next experimental contract will be chosen only after human review of this report.

