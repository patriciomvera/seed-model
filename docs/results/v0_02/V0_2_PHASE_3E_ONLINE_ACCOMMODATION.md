# V0.2 — Phase 3-E: online accommodation (EXPLORATORY)

> **Exploratory. Not frozen, not preregistered, not a confirmation.** Every scientific value in
> this phase carries `configuration_status = "exploratory_candidate"`: reversible, manifested
> and hashed, but explicitly not approved. Phase 3-E opens **discovery and validation** layouts
> only; the confirmatory split stays sealed. Nothing here reopens Phase 3-D.

## 1. The question

Phase 3-D asked whether a **frozen** `f_self` notices autonomous world change. Phase 3-E asks
the next question, and only that one:

> When the world begins changing on its own, does the agent observe its own prediction error,
> rewrite its forward model immediately, and predict better on the transitions that follow —
> without forgetting the consequences of its own actions?

The target is **not** perfect prediction and **not** zero residual. It is *measurable recovery*
after a perceptually effective autonomous change.

| Item | Value |
|---|---|
| Experiment id | `phase_3e_online_accommodation_v1` |
| Protocol version | `swm-p3e-0.1-exploratory` |
| Arm | `v02_binocular` only |
| Predictors | the five formally selected `f_self` checkpoints of `online_random_walk_bridge_v1` |
| Splits opened | `discovery`, `validation` |
| Splits sealed | `confirmatory_test` (and `calibration` is not opened either) |

## 2. The sensory-existence guard

Phase 3-D's exploratory object occupied a **median of four rays out of 154** and often moved
less than one ray bin per transition. A predictor cannot fail to predict a change it never
received, so a null result under that configuration cannot distinguish "the agent cannot model
autonomous change" from "the agent never saw any".

Phase 3-E therefore runs a **deterministic existence check before any predictor is loaded**
(`seed_world/phase3e_sensory.py`). It is built so that it *cannot* consult a predictor:
`assert_predictor_free()` parses the module's own source and refuses if it names a predictor,
a checkpoint, or a residual. Its only evidence is world geometry, raycasting, rendered horizon
strips, and the frozen encoder's output.

### 2.1 Fixed targets

Measured over *co-visible* moving transitions — the object in view both before and after the
world update, from **one fixed viewpoint**, so the agent's own motion contributes nothing:

| Target | Threshold |
|---|---|
| median object occupancy (both eyes summed) | ≥ 8 rays |
| median world-caused retinal displacement | ≥ 2 ray bins |
| rendered-strip change rate | ≥ 75% |
| encoded-latent change rate (ordered `[z_L; z_R]` pair) | ≥ 75% |

### 2.2 The ray-aligned ladder

One reference distance is read off the object-free ray geometry (the median finite ray range
along the run's own policy). Rung `k` then sets an occupancy target of `8 + 2k` rays and a
displacement target of `2 + 0.5k` ray bins at that distance, from which the radius and the
speed follow in closed form:

```
radius_k = d_ref * sin(N_k * rho / 4)                       # N_k/2 rays per eye
speed_k  = min(d_ref * tan(M_k * rho) / sin(pi/4), 0.60)    # median perpendicular fraction
```

`rho` is one ray bin (1.5584°). Radius and speed move **together**; the rung index is the only
knob; and after each rung the *observed* median object distance becomes the next rung's
reference, so the derivation converges on the geometry the run actually produces. The speed
clamp is the Phase 3-D velocity bound `speed_max_hard = 0.60`, which exists so the object can
never move faster than the agent's own maximum forward draw. Widening it would be a Phase 3-D
protocol decision and is out of scope here.

The whole ladder table is recorded in `sensory_guard.json`. No rung is ever compared using a
prediction residual.

### 2.3 What the guard found: the encoder's aperture

The binding constraint turned out **not** to be the ray discretization.

The rendered strip is `64 × 224`. The frozen `BitImageProcessor` resizes it so its *shortest*
edge is 256 — a 4× scale, giving `256 × 896` — and then **centre-crops** `224 × 224`. Only
`224 / 896 = 25%` of the strip's width ever reaches the model, taken from the middle. Because
the renderer lays the eye's rays linearly across the strip's columns, that is exactly the eye's
central 25% of field of view:

| Quantity | Value |
|---|---|
| retained strip columns | 84 … 140 of 224 |
| retained ray indices | 29 … 47 of 77 (19 rays per eye) |
| encoded field of view | **30° of each eye's 120°**, centred on its visual axis |
| left eye encoded window | `[+15°, +45°]` |
| right eye encoded window | `[−45°, −15°]` |
| encoded share of the 180° panorama | **1/3** |
| binocular overlap surviving encoding | **none — the two windows are disjoint** |

Two consequences follow, and both are structural facts about the inherited v0.1 perception
pipeline rather than choices of this phase:

1. **An object straight ahead is invisible to the encoder** even when both eyes' rays are full
   of it. Bearing 0° falls in the gap between the two centre crops.
2. **The binocular overlap the v0.2 morphology defines does not survive into the latent.** No
   world direction is encoded by both eyes, so no encoded disparity exists for the predictor to
   use, whatever the rays measure.

This is derived from the pipeline's own registered constants (`pipeline.DINOV2_PREPROCESSING`)
and validated directly against the frozen encoder by sweeping an object's bearing
(`tests/test_phase3e_accommodation.py::test_encoded_aperture_predicts_the_real_encoder`): the
latent moves for bearings near ±30° and does not move at 0° or ±75°.

### 2.4 When a target cannot be met

The guard never lowers a target. If the ladder exhausts, it selects deterministically — fewest
unmet targets, then the largest attained value on the criterion still unmet — records the
shortfall as a number, names the structural cause, and marks the report
`PASS_AT_RECORDED_BOUND`. The run then proceeds and the causal chain is reported link by link,
because "the agent did not accommodate" and "the change never reached the agent" are different
findings with different next steps.

### 2.5 What the guard measured (2026-08-15)

Seed reference distance: **2.774** (median finite ray range over 202,048 object-free rays).
The ladder ran all 24 rungs; radius grew from 0.151 to 2.162 while speed clamped at 0.600 from
rung 1 onward. Frozen result — `sensory_guard.json`, `guard_sha256 = eae63780fce15e45…`:

| Quantity | Value | Target | Met |
|---|---|---|---|
| object radius | **1.702** (rung 15) | — | — |
| object speed per transition | **0.600** (at `speed_max_hard`) | — | — |
| median occupancy, both eyes | **13 rays** of 154 | ≥ 8 | ✅ |
| median occupancy, left / right eye | 9 / 4 rays | — | — |
| median world-caused displacement | **2.032 ray bins** | ≥ 2.0 | ✅ |
| rendered-strip change rate | **100.0%** | ≥ 75% | ✅ |
| encoded-latent change rate | **67.7%** | ≥ 75% | ❌ |
| median rays whose reading changed | 14 | — | — |
| median object distance when co-visible | 6.02 | — | — |
| co-visible fraction of moving transitions | 18.6% | — | — |
| jointly visible in both eyes | 33.7% of co-visible | — | — |
| non-zero binocular disparity when jointly visible | **96.9%**, median 3.5 ray bins | — | — |

Phase 3-D's median occupancy of four rays is more than tripled and the object now moves just
over two ray bins per transition. The **latent** criterion is the one that does not pass, and
the ladder cannot fix it: the rate rises to ~68% around rung 15 and then *falls* again, because
a still larger object becomes visible from farther away and drifts back out of the two 30°
encoded windows. Within the sampled transitions the encoded-aperture predictor agrees with the
frozen encoder **96.9%** of the time, which is what identifies the aperture — not the object's
size, speed, or the ray discretization — as the binding constraint.

The guard therefore reports `PASS_AT_RECORDED_BOUND` with a shortfall of 0.073 (90.3% of
target), names the centre crop as the cause, and the run proceeds with the `perceptual change`
link explicitly marked as only partially established.

## 3. The exposure

One continuous stream per `(layout, stream)`:

```
 64 transitions : the object is present but static
256 transitions : the same object begins autonomous motion
```

Motion onset is the **only** environmental intervention. The agent's existing stochastic
random-walk policy, the periodic reset schedule and the collision solver all continue across it
unchanged. `MotionOnsetDynamics` switches on the source law as a function of `state.step` and
nothing else — no action, pose, percept or residual can reach it — and consumes no randomness
after initialization, so the trajectory stays a pure function of the initial state.

The bounded factorial:

```
5 formal checkpoints × 4 layouts (2 discovery + 2 validation) × 4 streams = 80 units
```

**One departure from the Phase 3-D reset configuration.** Phase 3-D's candidate interval is 32,
which divides the onset transition (64) exactly — every onset would coincide with a reset
teleport and the measured "shock" would be a reset artifact. The interval therefore moves to
**40**, which divides neither the onset nor any reporting-window boundary and spreads resets at
the same density across the static, early-moving and late-moving windows. The reset *policy*,
its RNG domain, its pose-validity rule and the collision semantics are untouched. Every window
statistic is additionally reported with post-reset transitions removed.

## 4. Causal online accommodation

For every checkpoint and every stream, two copies of the same weights:

```
f_anchor = permanently frozen reference
f_online = plastic online predictor
```

Both receive the identical observations, actions, targets and world trajectory. At every
transition:

```
1. observe z_t
2. receive the actual action a_t
3. predict z_hat_t+1 with the CURRENT parameters (both models)
4. observe z_t+1
5. score the PRE-UPDATE prediction error of both models
6. update f_online exactly once from (z_t, a_t, z_t+1)
7. the updated parameters are used only from the NEXT transition onward
```

The order is enforced by a state machine (`OnlineAccommodator`), not by the reading order of
the code: scoring before predicting, predicting twice, and scoring twice all raise
`CausalOrderViolation`. The scored prediction and the trained-on prediction are the **same
tensor**, computed before any of that transition's gradient existed.

`ordering_proof()` records how many optimizer updates had been applied when each prediction was
made; the series must be exactly `0, 1, …, n−1`. A leaked update makes an entry too large; a
reused prediction makes one too small. A per-transition parameter witness (the total L1 mass of
all parameters, in float64) shows the weights moving between every consecutive pair of
predictions.

| Setting | Value | Source |
|---|---|---|
| optimizer | `AdamW` | Stage B / online-bridge convention |
| weight decay | `1e-4` | inherited |
| gradient clipping | global norm `1.0` | inherited |
| prediction loss | equal-eye mean of `cosine + 0.10 · MSE` | inherited |
| **online learning rate** | **`1e-4` = `0.1 ×` the `1e-3` offline base** | this phase, fixed |
| scheduler | none | — |
| batch size | 1 transition per update | — |
| plasticity | on from the first transition | — |

Both models are initialised from the same formal checkpoint for **every** stream, and the
optimizer is rebuilt per stream. Canonical model-state hashes are recorded at each stream's
start and end for both models, together with L2 / max-abs parameter distances, so "`f_online`
changed and `f_anchor` did not" is measured rather than asserted. The encoder is frozen
upstream: the accommodation loop is handed latents and never receives an encoder at all.

## 5. What is measured

All residual metrics are computed from **pre-update** predictions only — the error each model
made using the parameters it held *before* that transition taught it anything.

| Window | Transitions |
|---|---|
| static baseline | `[0, 64)` |
| shock | `[64, 72)` |
| early moving | `[64, 128)` |
| late moving | `[256, 320)` |
| cumulative moving | `[64, 320)` |

Derived: the shock increase over static, the early-to-late recovery, the recovery fraction
`(early − late) / (early − static)` — reported as NaN, never clipped, when motion produced no
excess to recover from — and the late `f_anchor` − `f_online` difference.

Because the guard found that only the middle 25% of each eye is encoded, every window is also
reported **restricted to the transitions whose world change actually reached the encoder** —
`reaching_the_encoded_aperture`. The flag is per transition, computed by raycasting alone
against the retained ray indices, and it is a god's-eye sidecar that never touches a predictor
input. It is a stratification of the same residual series, not a second experiment: no
parameter, world, exposure or architecture changes with it. The static window is deliberately
absent from that stratum, because by construction the object does not move before the onset,
so no static transition can be in it.

Two probes run with **learning disabled**, on frozen snapshots of `f_online` taken at motion
onset (`pre_accommodation`) and at the end of the stream (`post_accommodation`), each evaluated
on the stream's static-world and moving-world transitions with the correct actions and with a
deterministically permuted action sequence. The snapshot's state hash is verified unchanged
after every probe.

**The experimental units are `(checkpoint, layout, stream)`.** Every aggregate is an unweighted
mean over those units. Individual transitions are never treated as independent replicates.

## 6. What would count as evidence

All five, together:

1. motion produces an initial positive surprise relative to the static baseline;
2. `f_online`'s residual falls from the early to the late moving window;
3. late `f_online` is below late `f_anchor`;
4. the direction is consistent across a majority of checkpoints and a majority of layouts;
5. correct-action predictions remain better than shuffled-action ones after adaptation.

Recovery to zero, or even back to the static baseline, is **not** required.

If they fail, the report names the first broken link of

```
world change → perceptual change → prediction surprise → weight update → future error reduction
```

rather than the outcome, and no learning rate, world configuration, exposure length or
architecture is tuned in response.

## 7. What the formal run found (2026-08-15)

80 units — 5 checkpoints × 4 layouts × 4 streams, 320 transitions each, 25,600 online updates
in total, on the real frozen encoder and the real formal weights. Pre-update residuals,
unweighted means over units:

| Window | `f_online` | `f_anchor` |
|---|---|---|
| static baseline | 0.054585 | 0.054435 |
| onset shock | 0.033757 | 0.033113 |
| shock − static | **−0.020828** | **−0.021322** |
| early moving | 0.044332 | 0.042176 |
| late moving | 0.052298 | 0.050263 |
| cumulative moving | 0.046091 | 0.044043 |
| early → late recovery | −0.007966 | — |
| late `f_anchor` − `f_online` | **−0.002036** | — |

Every one of the first four evidence conditions failed, and they failed in the same direction
in **all** 5 checkpoints and **all** 4 layouts. Only 5 units of 80 ended below their anchor.

Three things are worth separating.

**Motion produced no surprise — it produced the opposite, and not because of learning.** The
frozen anchor shows the *same* post-onset drop (−0.0213) as the plastic model (−0.0208), and
its whole moving phase is easier than its static phase (−0.0104). A frozen predictor cannot
learn, so this is a property of the exposure, not of accommodation. It is also consistent with
Phase 3-D's null `Δ_world` on matched branches. The static window is the stream's first 64
transitions, so "motion" and "later in the stream" are confounded in this design — but whatever
the cause, it is not a learning effect, and there was no positive surprise to accommodate to.

**The updates made the predictor slightly and uniformly worse.** After 320 online updates the
weights had moved (mean L2 1.366, relative 2.9%), and the late-window pre-update residual of
`f_online` sits 0.002 *above* `f_anchor`'s in every checkpoint and every layout. At `1e-4` on
single transitions, plasticity cost a little and bought nothing measurable here.

**Adaptation did shift the model, and it did cost static-world prediction.** With learning
disabled, `f_online` improved on its stream's moving-world transitions (`E_correct` 0.0460 →
0.0380) and degraded on its static-world transitions (0.0432 → 0.0493) — in **80 of 80 units**.
Action sensitivity survived and strengthened: shuffled minus correct rose from 0.0483 to 0.0527
on moving-world data, positive in 80 of 80 units, with ADI 0.515 → 0.583. So the agent never
stopped knowing that its own action matters; it traded a little static-world accuracy for
moving-world fit, on data it had trained on.

### 7.1 Restricted to the transitions where the change reached the encoder

Only **9.72%** of moving transitions carry any world change into the encoded latent — 18.6%
co-visibility times a ~52% aperture-hit rate, exactly as the guard predicted. Restricted to
those transitions, the same windows read very differently:

| Window | `f_online` | `f_anchor` |
|---|---|---|
| early moving | 0.12781 | 0.12533 |
| late moving | 0.16121 | 0.16084 |
| cumulative moving | 0.12283 | 0.12139 |
| early → late recovery | −0.04744 | −0.04797 |
| late `f_anchor` − `f_online` | **−0.00036** | — |

Two things follow, and they point in opposite directions.

**The prediction-surprise link does hold — it was diluted, not absent.** On the transitions
where the world's change actually reached the model, the residual is **0.128–0.161 against a
static baseline of 0.055** — two to three times higher. The agent is emphatically surprised by
autonomous change when autonomous change is delivered to it. Ninety percent of the moving phase
simply did not deliver any, which is why the unrestricted window means show nothing.

**The accommodation link does not hold, and the stratification makes that cleaner rather than
weaker.** On exactly those transitions, `f_online` after 320 online updates is
indistinguishable from the frozen `f_anchor`: a difference of −0.00036 overall, positive in 24
of 80 units, 2 of 5 checkpoints and 2 of 4 layouts — a coin flip. Both models get *worse* from
early to late by the same amount (−0.047 vs −0.048), so that drift is a property of the
exposure, not of learning. The dilution was not hiding an effect.

The causal chain's declared first broken link is therefore `perceptual change`, and the honest
summary of the whole chain is:

```
world change            ✅  the object moves, 0.6 world units per transition
perceptual change       ⚠️  100% of the rendered strip, ~9.7% of the moving transitions'
                            latents — the encoder's centre crop discards the rest
prediction surprise     ✅  on the delivered subset: 0.128-0.161 vs a 0.055 static baseline
                        ❌  in the unrestricted window means, where it is diluted away
weight update           ✅  25,600 updates, mean L2 1.366, every anchor bit-identical
future error reduction  ❌  even on the delivered subset, f_online = f_anchor to -0.0004
```

## 8. Running it

```bash
cd v0_2
python tools/run_phase_3e.py verify                    # configuration, guard status, blockers
python tools/run_phase_3e.py guard                     # the sensory-existence guard, alone
python tools/run_phase_3e.py smoke                     # 1 checkpoint x 1 layout x 1 stream
python tools/run_phase_3e.py formal                    # 5 x 4 x 4
```

`smoke` and `formal` run the same code with the same configuration and differ **only** in how
many checkpoints, layouts and streams they cover. Add `--encoder fixture` for an
infrastructure-only rehearsal; nothing computed that way is a scientific result.

No scientific parameter is a CLI flag. The object's radius and speed come from the guard and
are frozen in `phase3e_manifest.json` before any predictor is loaded.

## 9. Artifacts

| File | Contents |
|---|---|
| `sensory_guard.json` | the ladder, the measurements, the encoded aperture, the frozen configuration, hashed |
| `phase3e_manifest.json` | configuration, run shape, frozen object configuration, layouts, checkpoint manifest hash, encoder and environment provenance, hashed |
| `run_result.json` | window metrics, per-checkpoint and per-layout summaries, evidence conditions, causal chain |
| `unit_metrics.json` | every `(checkpoint, layout, stream)` unit, with its ordering proof and integrity record |
| `residual_series.json` | the pre-update residual time series for both models, so the analysis can be recomputed without re-encoding |
| `RESULT_SUMMARY.json` | the compact machine-readable summary |

Checkpoint binaries and encoder weights stay out of version control, exactly as in Phase 3-D.
