# EXP-005 protocol: visual pursuit of slow prey

## Scope and question

EXP-005 prospectively evaluates whether the existing Seed organism can acquire energy from two small visually presented prey, and whether its already installed acquired-memory packages change that result. Larval-zebrafish prey pursuit is a behavioral reference family only. This is not a calibrated biological model, biological validation, learned semantic food recognition, predictive interception, or evidence of biological equivalence.

Installed behavior consists of the disc body, binocular rays, ROM local controller, orientation, recovery, collision resolution, metabolism, and frontal capture. The `recovery_local` arm adds the existing bounded candidate-local association state; `recovery_local_spatial` also adds the existing one-anchor food-place state. Acquired state starts empty at every birth. No prey identity, world coordinate, trajectory, availability schedule, nutritional label, observer diagnostic, or future position is provided to controller or memory.

## Frozen design

There are 64 case bundles: 32 original and 32 reflected world strata. Each bundle has the same case pose, two phase values, deterministic direction schedule, and controller seed across six independently born lives: `static_small` and `moving_slow`, each with `recovery_rom`, `recovery_local`, and `recovery_local_spatial`. Thus the evaluation requires 384 lifetimes, each of 1,024 completed transitions or earlier exhaustion. Root seed is `2026092105`; analysis bootstrap seed is `202609210501`. The manifest fixes the case bundles, including the alternating reflected stratum, phases, signs, pose, and controller seed. Smoke uses two disjoint cases, the same six cells, and a 128-transition horizon.

The arena is 12 by 10 with the inherited inert triangle at `(4, 5)`, circumradius `0.45`. The body diameter is 1.0. The two prey have radius `0.05`, energy `0.25`, and orbit radius `0.75` around `(5.0, 3.5)` and `(6.0, 6.5)`. For moving prey, tangential speed is `0.05` per transition and angular speed is `0.05 / 0.75`; at completed time `t`, position is `center + 0.75 * (cos(phase + sign * angular_speed * t), sin(...))`. The static condition holds the corresponding time-zero position. Reflection negates phase and direction as well as reflecting the center, preserving the whole path's handedness. These are engineering approximations, not biological measurements.

The mouth is a radius-`0.10` disc centered `0.50` forward in body coordinates. Contact uses the resolved turn-then-translation body path and both scheduled prey endpoints, sampled synchronously at 32 deterministic substeps. Those substeps add no controller decisions, metabolic charge, or memory update. Binocular visual sampling remains inherited: bin-center ray sampling can leave small objects between rays and can have a near-mouth blind region. A ray intersection, a compact candidate, and an available prey are distinct facts.

## Transition and food lifecycle

At completed time `t`, the runner activates prey whose reappearance index is at most `t`, obtains the local binocular observation, selects one action through the existing arbitration hierarchy, and resolves weakness-adjusted collision-aware body motion plus scheduled prey motion. It then resolves deterministic simultaneous frontal captures, subtracts inherited metabolic cost, adds finite food energy with reserve capping, determines terminal status, integrates bodily motion, updates recovery and acquired memory from completed consequences, records passive diagnostics, and advances time once.

A capture at transition `t` sets `reappears_at_step = t + 9`: eight whole completed transitions are unavailable, and activation is checked at the next transition whose pre-action time equals 9. The latent moving trajectory continues while unavailable; reappearance uses the current scheduled position. Static prey remains at time-zero position. Feeding does not reset a life. A terminal organism cannot act or feed in a later transition.

## Analysis declared before evaluation

Restricted reserve in a window is the sum of recorded post-transition reserves whose completed steps fall in that inclusive window, divided by the fixed window length. A life that terminates early has a zero-reserve tail through the horizon. The primary endpoint is the mean paired full-horizon restricted-reserve difference `recovery_local_spatial - recovery_rom` within `moving_slow`.

All primary and descriptive intervals use 10,000 stratified paired bootstrap draws with seed `202609210501`: each draw resamples whole case bundles independently within the 32 original and 32 reflected strata, retains all six cells per selected bundle, and weights the two stratum means equally. The primary report gives the estimate, descriptive 95% linear-percentile interval, and positive/tied/negative bundle differences. Final scientific analysis rejects any input other than the complete 384-cell set.

Secondary descriptive contrasts are `recovery_local - recovery_rom` and `recovery_local_spatial - recovery_local` in each condition; `moving_slow - static_small` in each arm; and the primary contrast in transitions 1--512 and 513--1024 plus late minus early. All contrast identifiers include both arms (when applicable), condition, and window. The same records also yield four fixed 256-transition windows (1--256, 257--512, 513--768, 769--1024), survival, first capture with no-capture lives explicit, capture count/rate with zero after death, observed feeding gaps, absorbed energy, reserve-cap losses, association updates/retrieval hits, and spatial return use.

Observer-defined pursuit is a maximal run of transitions having both an `approach` decision and at least one inherited compact candidate. A candidate loss is an episode followed by no compact candidate. Capture-following-pursuit is a capture immediately after such an approach transition. These definitions use saved observer fields, do not infer visibility from proximity, and do not attribute a compact candidate to a prey identity. They therefore quantify ambiguous visual-candidate episodes, not verified target tracking. Late changes are experience-related observations to interpret alongside arm contrasts, exposure, and survival, not proof of learning.

The predeclared trajectory selection rule after evaluation is: lowest moving spatial-arm reserve, smallest primary paired advantage, and median moving spatial-arm reserve; break ties by case ID and deduplicate selected cases deterministically. Figures and scientific conclusions await evaluation.

## Persistence, deviation, and status

Each completed life is atomically written as one compatible checkpoint keyed by `(case_id, condition, arm)`. Identity includes configuration and manifest hashes, the executable input fingerprint, schema, mode, horizon, and record-integrity hash. A bounded invocation may use `--max-lifetimes`; valid compatible records are reused, incomplete `.tmp` files are ignored, and incompatible/corrupt records are rejected. Batching does not change case seeds, order, or horizon.

An earlier interrupted pre-freeze evaluation invocation printed completion for case `000` but did not leave a usable complete record or payload. It is a protocol deviation, not scientific evidence; the affected case is not described as wholly unseen and is not replaced. The frozen campaign will start its complete record set afresh under the corrected executable identity.
