# V0.2 — Phase 3-F energy foraging: natural local probe

**Date:** 2026-08-22 · **Identity:** `swm-p3f-0.3-energy-foraging-local-probe-v1` ·
**Parent protocol:** `swm-p3f-0.3-energy-foraging-exploratory`
**Result SHA-256:** `c7e3da766ba889a5d50612e3e945990ddf24a251d4df08b70163912014d6e754`

> **`NON_SCIENTIFIC_LOCAL_PROBE`.** One paired world seed, reduced counts, no preregistered
> threshold, no repetition. This probe licenses **no** claim about food understanding,
> successful learning, autonomy, or binocular superiority. The strongest permitted reading is
> the one in §8.

---

## 1. What ran

```bash
cd v0_2
python tools/run_phase_3f_energy.py local-probe --encoder real
```

The committed configuration was used **unchanged**. No parameter was altered before, during or
after the run.

| Setting | Value |
|---|---|
| Conditions | `hunger_two_eye_integrated`, `random_walk_baseline` |
| World seed | 0 (one paired seed) |
| Encoder | real frozen DINOv2-small; Stage A guard passed at load, `param_sha256 = 00d67c46…` |
| Food placement | ordinary episode-varying schedule, `704224d0…` |
| Forced outcomes | none |
| Bootstrap minimum / cap | 4 natural `FED` / 32 episodes |
| Learned episodes | 32 |
| Frozen evaluation episodes | 16 |
| Energy contract | full 192-transition (`E_0 = 0.75`, `−1/256`, `E_192 = 0`) |
| Evaluation external ε | 0.0 |
| Consolidation | none — **0 calls** |

Runtime **3378.3 s = 56.3 min**, inside the authorized 90-minute ceiling. No graceful stop was
needed; no attempt was overwritten or resumed.

---

## 2. Bootstrap — passed naturally

Both conditions received a **bit-identical** physical bootstrap: same layouts, same start
poses, same food schedule, same patrol action stream. Every figure below is identical for the
two conditions, which is the pairing working rather than a coincidence.

| | Value |
|---|---|
| Status | **`READY`** |
| Stopped because | the 4th natural `FED` event completed |
| Episodes required | **15** of a 32 cap |
| `FED` / `STARVED` | **4 / 11** |
| Feeding rate | 0.267, Wilson 95% `[0.109, 0.520]` |
| Forced resolution used | `false` |
| Threshold lowered / cap raised | `false` / `false` |

**Natural contact times** (transitions to contact), re-derived deterministically from the same
seeded streams — the aggregate record retains only the summary, and the re-derivation
reproduces its `mean = 62.0`, `median = 29.5` and `energy at contact = 0.51171875` exactly:

| bootstrap episode | layout | outcome | transitions | time to food | energy at contact |
|---|---|---|---|---|---|
| 2 | `p3d_layout_012` | `FED` | 5 | **5** | 0.734375 |
| 4 | `p3d_layout_012` | `FED` | 34 | **34** | 0.621094 |
| 11 | `p3d_layout_022` | `FED` | 184 | **184** | 0.035156 |
| 14 | `p3d_layout_012` | `FED` | 25 | **25** | 0.656250 |

The remaining 11 episodes starved at the full 192 transitions with `E = 0`. Episode 11 fed on
transition 184 of 192, with 3.5% of its energy left — the "reached food on the doorstep" branch
firing in a real bout, not a fixture.

§4 of the task does not apply: the cap was never reached.

---

## 3. Learned phase — 32 episodes, chronological blocks

Reported separately from bootstrap. `ε = 0.20` external exploration is active here.

### `hunger_two_eye_integrated`

| Block | Episodes | `FED` | `STARVED` | Rate | Capped time-to-food |
|---|---|---|---|---|---|
| 0 | 0–7 | 2 | 6 | 0.250 | 165.50 |
| 1 | 8–15 | 4 | 4 | 0.500 | 106.00 |
| 2 | 16–23 | 2 | 6 | 0.250 | 146.00 |
| 3 | 24–31 | 1 | 7 | **0.125** | 173.25 |
| **All** | 0–31 | **9** | **23** | **0.281** `[0.156, 0.454]` | **147.69** |

Time-to-food among successful episodes 34.44; mean energy at contact 0.619.
**The block series does not improve. It rises then falls, and the final block is the worst of
the four.** That is recorded as it stands.

### `random_walk_baseline`

| Block | Episodes | `FED` | `STARVED` | Rate | Capped time-to-food |
|---|---|---|---|---|---|
| 0 | 0–7 | 2 | 6 | 0.250 | 150.88 |
| 1 | 8–15 | 1 | 7 | 0.125 | 182.38 |
| 2 | 16–23 | 3 | 5 | 0.375 | 141.75 |
| 3 | 24–31 | 1 | 7 | 0.125 | 169.13 |
| **All** | 0–31 | **7** | **25** | **0.219** `[0.110, 0.388]` | **161.03** |

Time-to-food among successful episodes 50.43; mean energy at contact 0.557. The baseline
learns nothing, so its block-to-block movement is a direct picture of how much this metric
wanders on 8-episode blocks: `0.250 → 0.125 → 0.375 → 0.125`.

---

## 4. Frozen evaluation — 16 episodes, unseen placements

Weights frozen (`requires_grad_(False)`, eval mode, hashes identical to the trained agent),
zero parameter updates, external ε = 0.0, evaluation placements disjoint from every training
placement (32 evaluation vs 128 training placements, 0 shared, layouts disjoint).

| | `hunger_two_eye_integrated` | `random_walk_baseline` |
|---|---|---|
| `FED` / `STARVED` | **7 / 9** | **4 / 12** |
| Feeding success rate | **0.4375** `[0.231, 0.668]` | **0.250** `[0.102, 0.495]` |
| Capped time-to-food | 135.38 | 151.81 |
| Time-to-food when fed | 62.57 | 31.25 |
| Energy at contact | 0.509 | 0.632 |
| Collisions per transition | 0.458 | 0.615 |
| Mean path length | 27.29 | 21.14 |

**The two intervals overlap heavily.** On 16 episodes at one seed, 7/16 against 4/16 is not a
difference — and no threshold is registered to test it against, because that is open decision
O7. Note also that the learned condition's *uncapped* time-to-food is **worse** than the
baseline's (62.6 vs 31.3) while its capped figure is better, which is exactly the survivorship
pattern the design requires both numbers to be reported for.

---

## 5. Fallback, weights and diagnostic

### Patrol-fallback invocation

| Condition | Phase | fallback | learned selection | ε-explore | fallback rate |
|---|---|---|---|---|---|
| two-eye | learned | 0 | 3835 | 891 | **0.000** |
| two-eye | evaluation | 0 | 2166 | 0 | **0.000** |
| baseline | learned | 5153 | 0 | 0 | 1.000 (it *is* the patrol) |
| baseline | evaluation | 2429 | 0 | 0 | 1.000 |

The learned condition never fell back: no numerical tie and no non-finite value occurred in
6,001 selection events. Its behaviour is therefore driven by the learned value head rather
than by the patrol — the failure mode §10 of the protocol warns about did not occur here.
(During bootstrap the fallback is 100% by construction, reason
`bootstrap_no_learned_preference`.)

### Weight changes

| Module | Start hash | End hash | Changed |
|---|---|---|---|
| integrator | `4a92cc6fe7ca32ea…` | `bb0115d3a6d49169…` | **yes** |
| forward model | `af10d9980a7bc093…` | `0f87c2bc5a8ac037…` | **yes** |
| value head | `543448857138d798…` | `0d8494b1be7e92eb…` | **yes** |

Credit: **47 backward passes** (15 bootstrap + 32 learned), one per episode; 13 `FED` passes
and 34 `STARVED` passes; 7,086 value updates; `fed_terminal_targets_all_r_food: true`,
`starved_targets_all_zero: true`, `multi_pass_replay: false`, `optimizer_lineage_unchanged:
true`. Parameter counts: integrator 791,040, forward model 807,808, value 49,665.

**Passive checkpoints: 0 recorded.** The registered schedule is learned episodes 64/128/192/256
and the probe runs 32, so it never reaches one. That is the schedule behaving correctly at a
reduced shape, not a missing artifact.

### Causal hunger diagnostic

`EXPLORATORY_DIAGNOSTIC_ONLY`, `verdict: null`, `acceptance_threshold_defined: false`.
Belief and candidate set held fixed; only hunger varied; 8 samples from lived trajectories;
candidates never labelled by food coordinates.

| Quantity | h = 0.25 → h = 0.75 |
|---|---|
| Selection changed | 7 / 8 samples (0.875) |
| Ranking changed | 8 / 8 samples (1.000) |
| Mean action-value margin delta | **−0.000236** |
| Mean value-spread delta | −0.001269 |
| Fallback would fire | 0 at low hunger, 0 at high hunger |

Hunger is **not** being ignored by the value head — it reorders every probed candidate set.
But the margins move by ~2 × 10⁻⁴, which is small in absolute terms, and the sign is negative.
**No conclusion follows**: there is no acceptance criterion (O8), 8 samples is not a sample, and
"the ordering changed" is not "hunger causes search."

---

## 6. Workload actually performed

| Quantity | Value |
|---|---|
| Episodes | 63 per condition (15 bootstrap + 32 learned + 16 evaluation) |
| Transitions, two-eye | 9,252 (2,360 + 4,726 + 2,166) |
| Transitions, baseline | 9,942 (2,360 + 5,153 + 2,429) |
| Encoder calls | **18,630** — learned condition only; the baseline encodes nothing |
| Candidate evaluations | **90,015** = 15 × 6,001 learned-selection actions |
| Monte Carlo backward passes | 47 |
| Value updates | 7,086 |
| Passive checkpoint operations | 0 (schedule not reached at this shape) |
| **Consolidation calls** | **0** |
| Runtime | 3,378.3 s = 56.3 min |
| Peak memory | 0.91 GiB above the pre-run baseline (min available 1.85 GiB of 15.73 GiB) |

---

## 7. What was not done

No parameter was adjusted after seeing any outcome. No seed was retried. Food was not moved or
enlarged. The cap was not extended and the minimum was not lowered. No formal campaign, no
exposure guard, no notebook. The formal gate remained shut throughout —
`formal_campaign_authorizable: false`, blocked by `["O7", "O8"]`.

---

## 8. The only permitted reading

> The revised organism **did** complete a natural local energy-foraging lifecycle under the
> reduced exploratory configuration: it bootstrapped to four natural feeding events without
> assistance, ran an energy-bounded learned phase in which every episode ended in `FED` or
> `STARVED`, changed all three sets of weights causally through one bounded backward pass per
> episode, and was evaluated frozen on unseen placements.

Nothing further is claimed. In particular:

* the learned phase **did not improve across chronological blocks** — it ended on its worst
  block;
* the frozen-evaluation difference from the baseline (7/16 vs 4/16) has heavily overlapping
  intervals at one seed, and there is no registered threshold to test it against;
* the uncapped time-to-food was *worse* than the baseline's, which is why the capped figure
  alone would have been misleading;
* the hunger diagnostic shows the hunger input is used, and says nothing about whether it
  causes search.

This probe was permitted to fail scientifically, and on the learning question it did not
succeed. That result is preserved as it stands.
