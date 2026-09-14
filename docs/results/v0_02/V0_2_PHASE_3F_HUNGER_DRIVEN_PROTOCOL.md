# V0.2 — Phase 3-F: Hunger-Driven Agent Implementation Protocol

> **SUPERSEDED FOR FORMAL EXECUTION — 2026-08-22.** This protocol is preserved as the
> historical record of the hunger-reward design and remains valid as such. It **no longer
> authorizes a Phase 3-F formal run**: the episode's terminal structure, the teaching signal,
> the credit-assignment rule, the food-placement law and the consolidation cadence resolved
> below are superseded by
> [`V0_2_PHASE_3F_ENERGY_FORAGING_AMENDMENT.md`](V0_2_PHASE_3F_ENERGY_FORAGING_AMENDMENT.md),
> which reframes Phase 3-F as an energy-bounded foraging experiment. That amendment is itself
> exploratory and pre-implementation and authorizes no run; new executable protocol, campaign
> and checkpoint identities must be created before any formal Phase 3-F job. Read the
> amendment first.

## 1. Status and identity

> **Exploratory. Not frozen, not preregistered, not a confirmation.** Every scientific value
> in this phase carries `configuration_status = "exploratory_candidate"`: reversible,
> manifested and hashed, but explicitly not approved. Phase 3-F opens `discovery` and
> `validation` layouts only; the confirmatory split stays sealed. Nothing here reopens Phase
> 3-D or Phase 3-E, and nothing here amends a frozen, closing or result document.

| Item | Value |
|---|---|
| Experiment id | `phase_3f_hunger_driven_v1` |
| Protocol version | `swm-p3f-0.2-exploratory` (supersedes `swm-p3f-0.1-exploratory`) |
| Data namespace | `swm-p3f-0.1-exploratory` — frozen; seeds every RNG domain and names the perceptual lineage |
| Contract | [`V0_2_PHASE_3F_HUNGER_DRIVEN_CONTRACT.md`](V0_2_PHASE_3F_HUNGER_DRIVEN_CONTRACT.md) |
| Arm | `v02_binocular` |
| Date | 2026-08-16 · amended 2026-08-17 (§17) |
| Configuration module | `v0_2/seed_world/phase3f_config.py` |
| Entry point | `v0_2/tools/run_phase_3f.py` |

This document records **what was resolved and why**. The contract says what may be built; this
says what was built. Every open decision of contract §19 is closed here, each by the
contract's own resolution rule, and **no learned-agent outcome metric was consulted to close
any of them**.

**The interpretation limit, stated once.** Any Phase 3-F result is an exploratory engineering
result on one bounded configuration, one perception pipeline, one integrator, one
credit-assignment rule and one exploration schedule. It preregisters no direction, confirms
nothing, and licenses no statement about self/world individuation.

## 2. Selected perception pipeline, and the new lineage

Step Zero (contract §8) compared the legacy centre crop against **one** predeclared full-strip
candidate, with the frozen weights, the same rendered strips, the same worlds and seeds, and
exactly one variable moving.

| | legacy `legacy_centre_crop` | selected `full_strip_v1` |
|---|---|---|
| resize | shortest edge → 256 | whole strip → 224 × 224 |
| `do_center_crop` | **True** | **False** |
| rescale / normalize / RGB | ImageNet, unchanged | ImageNet, **identical** |
| retained rays per eye | **19 of 77** | **77 of 77** |
| encoded FOV per eye | 30° of 120° | **120° of 120°** |
| left / right encoded window | `[+15°, +45°]` / `[−45°, −15°]` | `[−30°, +90°]` / `[−90°, +30°]` |
| bearing 0° encoded | **no** | **yes, by both eyes** |
| jointly encoded binocular overlap | **none** | **60°, `[−30°, +30°]`** |
| `perception_pipeline_manifest` | `650a06789debc615…` | `a1c137fad1c084a4…` |

The selection rule was predetermined by the contract — *use the uniformly processed full-strip
pipeline if it includes the frontal field and passes the integrity checks* — and is applied,
not searched. It is **not** a performance comparison: no residual, latent norm, or downstream
metric enters it.

**The consequence, recorded where it cannot be missed.** Frozen encoder weights do not make
latents comparable when preprocessing changes; `param_sha256` certifies the weights, not the
pixels fed to them. Phase 3-F therefore opens a **new manifested perceptual lineage**:

* `lineage_id = SHA256(data_namespace | pipeline | perception_pipeline_sha256 | encoder_param_sha256)` — namespaced by the frozen **data** identity, not the protocol revision, so a scientific amendment cannot renumber the lineage of latents it did not touch;
* no legacy `f_self` checkpoint may be fed full-strip latents — `assert_no_legacy_reuse` and
  `assert_checkpoint_usable` refuse it by name, along with a new checkpoint under the legacy
  manifest and any checkpoint carrying no lineage at all;
* `assert_residuals_comparable` refuses a raw residual comparison across the two geometries;
* the legacy pipeline stays reproducible and unchanged, and every result already recorded
  under it stays valid under it. Nothing is retroactively repaired or invalidated.

## 3. Food geometry and placement law

| Item | Value | Source |
|---|---|---|
| sources per layout | **1** | contract §4 |
| shape | opaque regular 12-gon standing in for a disc | `phase3f_config.FOOD_N_VERTICES` |
| radius | **resolved by the guard** (§6) | contract §19 #2 |
| collidable | **no** — occludes rays, does not enter the collision world | Phase 3-D/3-E object convention |
| participates in raycasting | yes, through the ordinary first-person path | — |
| polygon `kind` | `"polygon"` — the neutral default, deliberately non-distinguishing | `geometry.Polygon.kind` is a debug-only god's-eye field |
| placement RNG | the `food` domain, keyed on **the layout id and nothing else** | `phase3f_seeds` |
| wall margin | whole source ≥ 0.5 inside the world | — |
| placement band | within `radius + 2.0` of a wall | where the bounded walk actually is |
| surface clearance | ≥ `radius + 0.25` off every static surface | — |
| contact rule | `hypot(body_centre − source_centre) ≤ body_radius + food_radius` | computed by the environment |

The placement band is a property of the **world**, never a cue: the agent receives no band, no
wall distance, and no placement rule. Because the `food` domain depends only on the layout id,
a source sits in the same place for every role, seed, episode and condition — no condition can
be handed an easier world, and no agent's behaviour can move its own food.

**Non-collidability is load-bearing.** It keeps the collision world bit-identical to the
unchanged Phase 3-D layout, so the exposure guard measures the unchanged random walk in the
unchanged geometry, and "reaching food" is never obstructed by the food itself.

## 4. Hunger, and the exact teaching signal

```
h_t ∈ [0, 1]                                   interoceptive, bounded
h_0        = 0.25
h_t+1      = min(1, h_t + 1/64)                ordinary transition
h_t+1      = 0.0                               on need resolution
r_drive_t  = max(0, h_t − h_t+1)               the ONLY food-linked teaching signal
```

The rectifier is the contract's §21.1 correction and it is the operative definition
everywhere:

* **ordinary hunger persistence or monotone increase produces exactly zero food-linked
  reinforcement** — `h_t+1 ≥ h_t`, so the difference is `≤ 0` and the rectifier returns `0`;
* **a saturated agent** (`h_t = h_t+1 = 1`) likewise receives **exactly zero**;
* **actual hunger reduction produces a positive bounded signal** — resolution is the only
  event that lowers `h`, so it is the only event with `r_drive > 0`, and because `h_0 = 0.25`
  every resolution pays at least `0.25`;
* **no negative payout exists at all.** The range is `[0, 1]`, never `[−1, 1]`;
* **proximity, bearing, visibility and food identity never enter.** `r_drive(h_t, h_t1)` has
  two arguments, both the agent's own hunger, and there is nowhere for a third to go.

`phase3f_hunger.py` imports no world, no geometry, no food module and no perception. That
absence is the structural form of Gate 2: the number could have been produced by the agent
from its own body alone.

An episode ends on resolution. **The agent does not perish** if hunger is unresolved; the
episode simply ends at its horizon with hunger high. Mortality is v0.3.

## 5. The role firewall

Contract §7.0 / §21.2, made structural in `phase3f_roles.py`:

| Role | Layouts | May do |
|---|---|---|
| `discovery_training` | 8 | move weights; carry the guard's registered criterion |
| `discovery_consolidation` | 8 | decide whether a candidate change is retained — nothing else |
| `validation_evaluation` | 8 | be measured, once, after every parameter is fixed |
| `confirmatory` | 16 | nothing: sealed, named only so it can be refused |

The two discovery roles **partition** the Phase 3-D discovery split by a fixed-seed
permutation (`ROLE_SPLIT_SEED = 3160816`) depending on nothing an agent ever observes.
Calibration layouts are not used by Phase 3-F at all.

`assert_role_permits(role, action)` is the single choke point: a caller that wants to move a
weight must name the role it is moving it for, and `validation_evaluation` raises for both
`plastic_update` and `consolidation_decision`. **No validation observation, metric or result
may alter** weights, learning rates, architecture, preprocessing, the exploration schedule,
the consolidation cadence or the acceptance threshold.

## 6. Exposure-sufficiency guard

Predictor-free and learned-policy-free **by construction**: `phase3f_guard.py` imports no
predictor, value head, integrator or learned policy, and `assert_predictor_free()` parses its
own source to prove it. Its only evidence is world geometry, the unchanged
`policy.random_walk_action`, contact geometry, and episode bookkeeping.

**The ladder** (contract §7.2). One index, two quantities moving together, first passing rung
wins, every rung recorded whether it passed or not, **no target ever lowered**:

```
rung k:  horizon = 64 + 32k    food radius = 1.00 + 0.20k    k = 0 … 6
```

Rung 0 is exactly the shape the contract first fixed. Sample: 8 `discovery_training` layouts ×
4 seeds × 64 episodes = **2,048 episodes** per rung.

**The registered criterion, applied exactly** (contract §7.2.1) — all must hold:

| Criterion | Threshold |
|---|---|
| sufficiency | Wilson 95% lower bound on the per-episode contact rate `≥ 0.20` |
| non-triviality (rate) | Wilson 95% upper bound `≤ 0.80` |
| non-triviality (time) | median transitions to first contact `≥ 8` |
| coverage (layout) | every `discovery_training` layout `≥ 8` contacts |
| coverage (cell) | `≥ 90%` of the 32 `(layout, seed)` cells `≥ 1` |
| resolution floor | expected resolutions in the 1,024-episode training exposure `≥ 200` |

**Resolved 2026-08-16** — `exposure_guard.json`:

| | Value |
|---|---|
| selected rung | **4** |
| **episode horizon** | **192 transitions** |
| **food radius** | **1.8** |
| observed contact rate | **0.2393**, Wilson `[0.2213, 0.2582]`, 490 of 2,048 |
| median transitions to first contact | **31** |
| minimum contacts per layout | **48** |
| `(layout, seed)` cells with ≥ 1 contact | **32 of 32** |
| expected resolutions in the training exposure | **226.6** ≥ 200 |
| rungs 0–3 | recorded, failed sufficiency, retained in the artifact |

The four earlier rungs are part of the record, not discarded: rung 0 measured `0.0908`
`[0.0791, 0.1040]`, and the climb to rung 4 is the contract's §7.3 adjustment path, executed
mechanically rather than by judgement. **No threshold was lowered at any point.**

A confirming pass at the selected rung on `discovery_consolidation` is recorded separately.

## 7. Integrated sensorimotor state

```
b_t = Integrator(z_left_t, z_right_t, hunger_t, b_t-1, action_t-1, prediction_error_t-1)
```

One bounded recurrent integrator, one width, **no sweep**:

| Condition | Module | Input | Belief | Integrator params |
|---|---|---|---|---|
| `hunger_two_eye_integrated` | `nn.GRUCell` | 772 = 768 + 4 | 256 | **791,040** |
| `hunger_single_eye_integrated` | `nn.GRUCell` | 388 = 384 + 4 | **354** | **790,128** |
| `hunger_two_eye_stateless_capacity_matched` | `Linear(772,768) → GELU → Linear(768,256)` | 772 | **256** | **790,528** |

The interoceptive 4-vector is `[hunger, prev_turn, prev_forward, prev_error]`. The integrator
receives **no** hand-authored correspondence, disparity channel, interocular distance, angle
or geometric label.

The recurrent state is zeroed **at episode boundaries and nowhere else**. Gradients are
truncated at the transition boundary (`BPTT_TRUNCATION = 1`): `b_t` is computed from a
detached `b_t-1`, so the integrator learns through one step. Bounded and recorded, not silent.

**Per-eye recoverability is measured, not assumed.** `eye_recovery_probe` fits a ridge decoder
from the belief back to each eye's latent separately and reports `left_r2`, `right_r2` and
their asymmetry. The probe is a diagnostic and is **never** an agent input.

## 8. Phase 3-F predictor

Stage B's `BinocularResidualActionForwardModel`, carried forward mechanically, adapted in
exactly one place: the trunk consumes the **belief** where Stage B consumed the raw latent
pair.

```
action encoder : Linear(2,32) GELU Linear(32,32) GELU
trunk          : Linear(belief_dim+32, 512) GELU LayerNorm
                 Linear(512,512) GELU LayerNorm Linear(512,768)
output         : predicted_z_lr_next = z_lr_t + delta
```

Inherited unchanged: the frozen action normalization over the unchanged support, the residual
output convention, the training loss (equal-eye `cosine + 0.10·MSE`), the reported residual
(equal-eye mean **cosine only**), the optimizer family, weight decay `1e-4` and gradient
clipping at global norm `1.0`. The two metrics intentionally differ and are never conflated
(Stage B contract §7.3/§7.4, §14.2). The residual head does **not** start near zero, so an
untrained model does not begin at copy-last (§14.4) — documented, not assumed.

**Not inherited: the weights.** New predictor instances are trained on new latents under the
selected pipeline. `CheckpointIdentity` binds condition, pipeline, lineage id, perception
manifest hash, encoder checksum, belief width, state hash, init seed, training role and update
count into one record, so a checkpoint can never be silently paired with the wrong pixels.

Learning rate: `1e-4` = `0.1 ×` the authoritative offline base `1e-3`, **derived in code, not
typed**, exactly as Phase 3-E derived its one online rate. One value, no scheduler, no sweep.

## 9. Drive value, credit assignment, action selection

```
V_drive(b_t, h_t)          MLP: Linear(belief_dim+1,128) GELU Linear(128,128) GELU Linear(128,1)
TD(0)   target = r_drive + γ · V(b_t+1, h_t+1),   γ = 0.95
                = r_drive                          when the transition resolved (terminal)
```

* a **resolution terminates** the episode, so nothing bootstraps past it and the return of
  that episode is exactly the hunger the agent shed;
* a **horizon truncation is not terminal** and bootstraps normally, so the horizon never
  teaches the agent that time itself is fatal;
* **no replay buffer at all** in stage 1: each update consumes the agent's own current
  transition, exactly once, in order. Nothing else is available to it;
* `td_target` raises on a negative `r_drive`: the signal is rectified and has no negative
  branch;
* **no demonstrations, successful routes, expert trajectories or privileged state labels.**

**Candidate-action set** — 15 candidates over the **unchanged** support:

```
turns   = {−20°, −10°, 0°, +10°, +20°}      (support: policy.MAX_TURN_DEG = 20°)
forwards= {0.2, 0.4, 0.6}                    (support: policy.MIN_FORWARD/MAX_FORWARD)
```

The set is a discretization of the existing support, never an extension of it; a config
assertion checks every candidate lies inside it.

**Selection:**

```
for each candidate a:
    z_hat(a) = Forward_phase3f(b_t, z_lr_t, a)
    b_hat(a) = Integrator(z_hat(a), [h_hat, a, e_t], b_t)
    score(a) = V_drive(b_hat(a), h_hat)
select argmax; components (drive_value, predicted_error) are named and logged separately
```

`h_hat` is the agent's own interoceptive dynamics evaluated for the **non-resolving** case:
the agent does not get to assume a candidate resolves anything, which is exactly the
assumption a progress signal would smuggle in.

**`phase3f_value.py` imports no world module** — no `geometry`, `collision`, `layouts`,
`raycasting`, `pose`, `phase3f_food` or `phase3f_episodes` — and `assert_world_free()` parses
its own source to prove it. There is no wall-avoidance rule, no `if wall ahead, turn`, and no
privileged progress term anywhere in the score.

**Exploration schedule** (manifested, never tuned on performance): the first **8** episodes of
every `(layout, seed)` cell are pure unchanged random walk; afterwards the agent selects among
candidates with a fixed exploration rate **ε = 0.20**, and an exploring step draws from the
same unchanged continuous walk. No annealing.

## 10. Two-timescale learning

**Fast accommodation** is the belief update, every transition, no weight change required.

**Slow consolidation**: a frozen `stable` reference and a `plastic` candidate. Every **8**
training episodes the candidate is proposed and tested on `discovery_consolidation` episodes
with learning disabled, against the stable reference. It is retained only if **all** hold:

| Check | Rule |
|---|---|
| improves prediction or resolution | mean residual lower, or resolution rate higher |
| preserves positive action sensitivity | `shuffled − correct > 0` |
| does not destroy self-prediction | relative residual increase `≤ 0.10` |
| holds across more than one episode | `n_episodes > 1` |

On **reject**, the plastic model is restored from the stable reference — the recovery path,
taken rather than described — and the restoration is hash-verified. Every proposal records
before/after state hashes, per-component L2 parameter distances, the evidence, and the verdict.

> **Weight movement is not evidence of improvement.** Phase 3-E applied 25,600 real updates,
> moved the weights by a mean L2 of 1.366, and ended indistinguishable from the frozen copy it
> started as. Nothing is described as an improvement unless the registered rule passed.

## 11. Causal ordering

Enforced by a state machine (`CausalLoop`), not by the reading order of the code:

```
1. observe both eyes and encode      -> z_lr_t
2. integrate                         -> b_t
3. choose an action
4. PREDICT with the CURRENT parameters
5. act; the environment resolves contact from privileged state
6. observe z_lr_t+1 and the hunger change -> r_drive
7. SCORE the pre-update prediction
8. UPDATE the predictor once and the value head once, from this transition alone
9. updated parameters are used only from the NEXT transition onward
```

`predict()` while awaiting a score, `score()` before a prediction, and `update()` before a
score all raise `CausalOrderViolation`. `ordering_proof()` requires
`updates_at_prediction == [0, 1, …, n−1]` exactly: a leaked update makes an entry too large, a
reused prediction makes one too small. The scored tensor and the trained-on tensor are the
**same tensor**, computed before that transition's gradient existed.

## 12. Controls and capacity arithmetic

| Condition | What it isolates |
|---|---|
| `hunger_two_eye_integrated` | the condition under test |
| `random_walk_baseline` | the existing unchanged policy, same worlds, seeds, episodes, horizon |
| `hunger_single_eye_integrated` | one eye; capacity-matched, coverage deliberately not |
| `hunger_two_eye_stateless_capacity_matched` | temporal persistence, and nothing else |

Single-eye capacity match: **791,040 vs 790,128** integrator parameters — a difference of
**912 (0.115%)**, achieved by widening the hidden state from 256 to 354 because a 388-wide
input needs a wider state to reach the same count.

**What is not matched, and is reported with every reading of it:** the single-eye control sees
120° of the 180° panorama, and the non-integrated control has zero integrator parameters and
no temporal persistence. Both are intended, both are recorded in `capacity_report()`, and
neither is argued away. Two-eye superiority may not be attributed to integration when
parameter count or encoded coverage explains it.

## 13. Formal campaign, seeds and artifacts

**Matrix:** 4 conditions × 4 seeds = **16 jobs**, derived from frozen configuration, campaign
hash recorded. One job = one `(condition, seed)`; it trains on all `discovery_training`
layouts, consolidates on `discovery_consolidation`, and is measured once on
`validation_evaluation`.

**RNG domains** (`phase3f_seeds.py`), all namespaced to `swm-p3f-0.1-exploratory`:

| Domain | Depends on |
|---|---|
| `food` | **the layout id, and nothing else** |
| `episode` | role, layout, seed, episode |
| `policy` | role, layout, seed, episode |
| `explore` | role, layout, seed, episode, condition |
| `init` | condition, seed |

`food`, `episode` and `policy` are **condition-independent**, so every condition faces the same
world and the same start poses. A forbidden key component raises rather than silently
producing a different number.

**Artifacts committed:** `step_zero.json`, `exposure_guard.json`, `role_manifest.json`,
`campaign.json`, per-job `run_result.json`, `emergence_ledger.json`,
`EMERGENCE_LEDGER.txt`. **Kept out of Git:** encoder weights, checkpoint binaries, latent
arrays, caches, and full per-transition trajectories at formal scale.

**Stopping rules:** a completed job is revalidated by re-reading its record and re-checking its
hash, then skipped. A failed or partial job is **never resumed in place** — a retry claims a
new attempt directory and reruns from the same registered seed. A campaign stops at the first
failure.

**Authorization:** a formal job requires the exact token
`I-HAVE-SEPARATE-AUTHORIZATION-FOR-A-PHASE-3F-FORMAL-RUN`, a matching protocol hash, a passing
Step Zero record and a passing exposure guard. No default, test or ordinary tool path supplies
the token.

**No scientific value is a CLI flag.** There is deliberately no `--condition`, `--seed`,
`--layout`, `--lr`, `--horizon`, `--radius` or `--epsilon`. The horizon and radius come from
the guard; everything else from `phase3f_config`.

## 14. Emergence Ledger

Gate C (`INSTINCT.md`, deferred discipline 1) becomes **operative** at Phase 3-F. Every result
carries a machine-readable and a human-readable ledger classifying each behaviour into exactly
one origin: `hard_coded_world_physics`, `hard_coded_instinct`,
`learned_predictor_integrator_value_policy`, `artifact_or_debugging_intervention`.
`inter_agent_interaction` is present and **structurally empty** — one agent; a second is v0.4.

Pre-registered before any result: hunger exists → hard-coded instinct; food contact resolves
hunger → hard-coded world physics; food recognition, searching behaviour, and route/obstacle
behaviour → potentially learned, claimable only because nothing preinstalled them.

> **Smoke behaviour is never evidence of emergence.** A ledger attached to a smoke record
> carries `claimable: false` on every row.

## 15. Open decisions — all closed

| Contract §19 | Resolution |
|---|---|
| 1 integrator | `nn.GRUCell`, hidden 256; width set by capacity arithmetic against the controls |
| — stateless control (amended 2026-08-17) | `Linear(772,768) → GELU → Linear(768,256)`, 790,528 parameters; hidden width set by capacity arithmetic |
| 2 food geometry | 12-gon, radius **1.8**, boundary band, non-collidable — resolved by the guard ladder |
| 3 hunger init/scaling | `h_0 = 0.25`, `+1/64` per transition, `0.0` on resolution — arithmetic on the rung-0 horizon |
| 4 exposure threshold | already fixed by the contract; applied exactly, never lowered |
| 5 credit assignment | **TD(0)**, γ = 0.95, terminal bootstrap 0, truncation bootstraps |
| 6 value representation | **`V_drive(b_t, h_t)`**, scored through the forward model |
| 7 exploration transition | 8 bootstrap episodes per cell, then fixed ε = 0.20, no annealing |
| 8 consolidation rule | every 8 training episodes, four checks, evidence from `discovery_consolidation` only |
| 9 capacity/coverage matching | 0.115% parameter difference; coverage difference reported |
| 10 full-strip candidate | direct 224 × 224 resize, `do_center_crop = False` — registered before Step Zero ran |

None was resolved by inspecting any learned-agent outcome metric.

## 16. Running it

```bash
cd v0_2
python tools/run_phase_3f.py verify           # protocol, hashes, roles, firewalls, blockers
python tools/run_phase_3f.py step-zero        # the perception audit, alone
python tools/run_phase_3f.py exposure-guard   # predictor-free; climbs the ladder
python tools/run_phase_3f.py smoke            # bounded engineering shape, real encoder
python tools/run_phase_3f.py campaign --dry-run
python tools/run_phase_3f.py formal-job --job <id> --token <TOKEN>
python tools/run_phase_3f.py campaign --token <TOKEN>
python tools/run_phase_3f.py workload         # registered counts, read-only
python tools/run_phase_3f.py status
```

`--encoder fixture` runs an infrastructure-only rehearsal; nothing computed that way is a
scientific result.

---

## 17. Amendment — 2026-08-17: the fourth condition is capacity-matched

**Applied before any formal job existed.** No formal scientific artifact is rewritten. The
engineering smoke produced under the previous definition is retained beside the corrected one,
in its own campaign-keyed directory, rather than relabelled.

### 17.1 What changed, and why

The fourth condition was `hunger_two_eye_non_integrated`: the raw ordered concatenation,
**zero** integrator parameters. That made it differ from the condition under test in **two**
variables at once — temporal persistence *and* roughly 791,000 parameters — so any advantage
of the recurrent integrator over it would have been explained equally well by capacity. That
is exactly the confound §12 already forbids.

It is replaced by `hunger_two_eye_stateless_capacity_matched`:

```
Linear(772, 768) -> GELU -> Linear(768, 256)
593,664 + 196,864 = 790,528 parameters
```

against the recurrent cell's 791,040 — a difference of **512 (0.065%)**, inside the registered
0.1% tolerance for that pair. The hidden width 768 is *set by that arithmetic*, not chosen from
alternatives, and GELU is the repository's established activation (the v0.1 predictor, the
Stage B action encoder and trunk, the Phase 3-F forward model and the drive-value head all use
it). No activation and no width was compared.

### 17.2 What the comparison isolates

```
capacity-matched instantaneous two-eye fusion
versus
capacity-matched recurrent two-eye integration
```

Both conditions are two-eye, ordered left/right, full-strip, hunger-conditioned,
action-conditioned and error-conditioned; both emit a 256-wide belief; both feed the same
forward model, the same value head and the same action-selection machinery. The stateless
control satisfies **same current inputs → same output** mechanically: `b_prev` is accepted and
never read, and `assert_stateless` feeds the module eleven histories — including one produced
by actually walking a divergent five-step prefix — and requires a maximum output deviation of
exactly `0.0`. The recurrent condition deviates by ~2.8 × 10³ on the same probe, because its
hidden state contains prior experience.

**This does not isolate stereo disparity.** It isolates temporal persistence under the
registered two-eye pipeline, and no stronger reading is licensed.

### 17.3 Identity handling

| | before | after |
|---|---|---|
| protocol version | `swm-p3f-0.1-exploratory` | **`swm-p3f-0.2-exploratory`** |
| protocol SHA-256 | `9ba74038ceb93673…` | recomputed on this file |
| campaign SHA-256 | `4b2a3eb31ae7596c…` | **`692bd5d08b3f282f…`** |
| data namespace | `swm-p3f-0.1-exploratory` | **unchanged, frozen** |

The **data namespace** is deliberately separated from the protocol revision. It seeds every
RNG domain and names the perceptual lineage — that is, it identifies *the world the agent
faces and the pixels it sees*, which this amendment did not touch. Folding the scientific
revision into it would have moved every food source and invalidated the committed exposure
guard: an integrity conflict manufactured by bookkeeping. Keeping the two identities separate
is what lets a revision be honest about what it changed and what it did not.

`gate_carry_forward()` proves that rather than asserting it: it re-checks the selected
pipeline, the perception manifest, the lineage id, the encoder checksum, the RNG namespace,
the ladder table, the criterion thresholds and the training exposure against the committed
Step Zero and exposure-guard records. All eight checks pass, so both gates are **carried
forward unchanged, with their recorded hashes intact**, and neither was regenerated.

| Artifact | Status |
|---|---|
| `step_zero.json` `7bbed85d2ce9971b…` | unchanged, carried forward |
| `exposure_guard.json` `80395238 78da64c5…` | unchanged, carried forward |
| perception manifests `a1c137fa…` / `650a0678…` | unchanged |
| `lineage_id` `1d361fcf999b729c…` | unchanged |
| selected rung 4 — horizon 192, radius 1.8 | unchanged |

The retired identity `hunger_two_eye_non_integrated` is refused by name in `belief_dim`,
`build_integrator`, `make_identity` and `assert_checkpoint_usable`, so a stale artifact is
rejected rather than silently reinterpreted. **No artifact may claim compatibility with both
campaign hashes.**

### 17.4 Checkpoint identity

`CheckpointIdentity` now additionally binds the **integrator family**, the **stateless flag**,
the **integrator input width**, the **integrator parameter count**, the **protocol hash** and
the **campaign hash**. This is load-bearing rather than decorative: since the amendment the
recurrent and stateless two-eye conditions share a belief width of 256 and agree on parameter
count to 0.065%, so shape alone can no longer tell them apart. `assert_checkpoint_usable`
refuses a recurrent checkpoint under the stateless condition and the reverse, a retired
zero-parameter artifact, a checkpoint carrying a superseded protocol version, and any
cross-condition reuse.

### 17.5 Registered workload

A deterministic, configuration-derived workload record is exposed through
`run_phase_3f.py workload` and through `verify`. It reports counts only — conditions, seeds,
jobs, episodes, transitions, eye-encoder calls, candidate evaluations, which conditions train
parameters, and the durable artifact categories. **It estimates no wall-clock time**, because
the repository has no measured throughput to estimate from; a GPU smoke supplies the rate and
combines it with these counts outside the repository. It is operational metadata and may never
be consulted to choose a design value.

### 17.6 What did not change

`r_drive`, hunger dynamics, food geometry and placement, Step Zero preprocessing, the
perception-pipeline manifest, encoder weights and hash, the exposure-guard ladder, the selected
rung, the episode horizon, the TD rule, the discount, the exploration schedule, the candidate
actions, the consolidation cadence, the split roles, the validation firewall, the confirmatory
sealing, the single-eye control, the random-walk baseline, the seeds, the number of conditions
and the number of formal jobs. The campaign remains **4 conditions × 4 seeds = 16 jobs**.
