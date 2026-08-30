# V0.2 — Phase 3-F: Energy-Bounded Foraging Implementation Protocol

## 1. Status and identity

> **Exploratory, pre-formal, and mechanically unable to authorize a campaign.** Every
> scientific value in this document carries `configuration_status = "exploratory_candidate"`:
> reversible, manifested and hashed, but explicitly not approved. Open decisions **O7** and
> **O8** are unresolved, and while they are, `authorize_formal` raises for every input before
> it examines a token. No token is minted. Nothing here reopens Phase 3-D or Phase 3-E, and
> nothing here amends a frozen, closing or result document.

| Item | Value |
|---|---|
| Experiment id | `phase_3f_energy_foraging_v1` |
| Protocol version | `swm-p3f-0.3-energy-foraging-exploratory` |
| Data namespace (RNG, food schedule) | `swm-p3f-0.3-energy-foraging-exploratory` — **new** |
| Perception lineage namespace | `swm-p3f-0.1-exploratory` — **frozen** |
| Amendment | [`V0_2_PHASE_3F_ENERGY_FORAGING_AMENDMENT.md`](V0_2_PHASE_3F_ENERGY_FORAGING_AMENDMENT.md) |
| Contract | [`V0_2_PHASE_3F_HUNGER_DRIVEN_CONTRACT.md`](V0_2_PHASE_3F_HUNGER_DRIVEN_CONTRACT.md) |
| Historical protocol (superseded) | [`V0_2_PHASE_3F_HUNGER_DRIVEN_PROTOCOL.md`](V0_2_PHASE_3F_HUNGER_DRIVEN_PROTOCOL.md) |
| Arm | `v02_binocular` |
| Date | 2026-08-22 |
| Configuration module | `v0_2/seed_world/phase3f_energy_config.py` |
| Entry point | `v0_2/tools/run_phase_3f_energy.py` |

This document records **what was built and why**. The amendment says what may be built; this
says what exists. It resolves amendment open decisions **O1–O6** and **O9–O11**; **O7** and
the acceptance-threshold half of **O8** remain open by design.

### 1.1 The historical identities, preserved and unauthorized

| Identity | Value | Status |
|---|---|---|
| Protocol version | `swm-p3f-0.2-exploratory` | historically valid; **unauthorized for formal execution** |
| Protocol SHA-256 | `db712099911d115026c6c6771f21ae4f16f957a29d42002890f099114fc25307` | historically valid; **no longer authorizes** |
| Campaign SHA-256 | `692bd5d08b3f282f88e03c4abbe03cf22c21ddd25a795bf693e99caac44eb17e` | historically valid; **no longer authorizes** |
| Data namespace | `swm-p3f-0.1-exploratory` | frozen; retained as the **perception lineage** namespace |

Nothing recorded under them is invalidated, relabelled or repaired. The historical modules
(`phase3f_config.py`, `phase3f_episodes.py`, `phase3f_agent.py`, `phase3f_value.py`,
`phase3f_consolidation.py` and the rest) are **unchanged** — this implementation adds a
parallel `phase3f_energy_*` path rather than mutating the record, which is why all 660
pre-existing v0.2 tests still pass without a single one being scoped down or weakened.

### 1.2 Two namespaces, and why they had to separate

The historical `DATA_NAMESPACE` did two jobs at once: it seeded every RNG domain **and** named
the perceptual lineage. The revised design needs those to move independently.

* The **world changed**: food now varies per episode, so the RNG namespace must advance or the
  stream would describe a schedule no agent faces.
* The **pixels did not change**: the full-strip pipeline, its manifest `a1c137fa…` and the
  frozen encoder checksum are untouched, so `lineage_id` must **not** move — otherwise the
  committed `step_zero.json` would go stale and Step Zero would have to be re-run to satisfy a
  bookkeeping change that touched no pixel.

Splitting them is what lets both constraints hold. `lineage_id` is verified byte-identical to
the historical `1d361fcf999b729c…` by a test that reads the committed Step Zero record.

**The interpretation limit, stated once.** Any result from this path is an exploratory
pre-formal engineering result on one bounded configuration. It preregisters no direction,
confirms nothing, authorizes no campaign, and licenses no statement about semantics,
understanding or self/world individuation.

---

## 2. The energy contract (amendment §5, O-decision-free)

```
E_t ∈ [0, 1]                       energy: an internal bodily resource
E_0   = 0.75                       initial energy
h_t   = 1 - E_t                    hunger is deficit, not an independent state
h_0   = 0.25

non-resolving transition:
    E_t+1 = max(0, E_t - 1/256)

horizon H = 192:
    E_192 = 0.75 - 192/256 = 0      exactly
    h_192 = 1.0
```

Both constants are exact binary fractions (`3/4`, `2**-8`), and every intermediate energy is an
integer multiple of `2**-8` in `[0, 0.75]`. The endpoint is reached **exactly** under IEEE-754
double arithmetic, not within a preregistered tolerance — asserted at import and again by the
test suite.

**The horizon is derived, never configured beside the contract.**
`transitions_to_exhaustion(E_0) == 192`, and `assert_horizon_matches_energy` refuses any other
bound. This is what makes "there is no neutral timeout" a mechanism instead of a convention: a
bout cannot run out of permitted transitions before it runs out of energy, because the two
numbers are the same number. An earlier draft passed the horizon independently and produced a
bout that had neither fed nor starved; the derivation removes that possibility at every run
shape, including reduced engineering fixtures.

| Property | Value |
|---|---|
| Metabolic cost | constant, **action-independent** |
| Moving vs turning cost | identical (deferred) |
| Hunger saturation before the horizon | none — `h < 1` at every `t < 192` |
| Energy/hunger module imports | no world, no geometry, no food, no perception |

### 2.1 Exact causal ordering of a transition

```
1.  Observe the current binocular state and the current energy.
2.  Select a NOMINAL action, causally, from currently available information only.
3.  Compute the EFFECTIVE action from the current energy.
4.  Apply motion and collision mechanics.
5.  Render and encode the resulting observation.
6.  Test physical food contact.
7.  If contact occurred:
        emit FED; energy -> 1.0 in the terminal record; emit one r_food = 1.0;
        terminate BEFORE metabolic depletion.
8.  Otherwise deplete by exactly 1/256 and recompute hunger as 1 - energy.
9.  If energy reached zero: emit STARVED with terminal target 0.0; otherwise continue.
```

A contact achieved on the **final** available transition counts as `FED`, because contact is
tested at step 6 and depletion happens at step 8. Both branches are covered by explicit
endpoint tests.

### 2.2 Terminal events

| Outcome | Condition | Terminal target |
|---|---|---|
| `FED` | physical contact before exhaustion | `r_food = 1.0`, one transition only |
| `STARVED` | energy reaches zero without contact | `0.0` |

There is no third outcome. `r_drive = max(0, h_t − h_t+1)` is **not** used anywhere in the
revised path; the historical module still exists and the revised runner never calls it.

---

## 3. O1 — Minimal hunger-conditioned search

**Frozen, and deliberately not a run-and-tumble controller.**

* A registered locomotor action is attempted on **every** non-terminal transition.
  `assert_not_idle` refuses any action with zero forward component, and every one of the 15
  registered candidates has `forward > 0`.
* A collision may leave realized displacement at exactly zero. The transition still happened
  and still cost `1/256`.
* Before learned values exist, and whenever candidate values are numerically tied or
  non-finite, the agent falls back to the **registered non-directional patrol**
  (`policy.random_walk_action`) — never to immobility.
* During the learned phase, external exploration is fixed at `ε = 0.20`. No annealing.
* The learned selector scores the existing 15 candidates through the forward path, the
  binocular belief and `V_food(b_t, h_t)`.
* Hunger is supplied to the value system. **Whether the model uses it is an empirical
  diagnostic** (§9), not something the policy code fakes. There is no desperation curve.

### 3.1 The one bodily weakness rule

```
translation_scale(E_t) = clip(E_t / E_0, 0, 1)
```

| Applies to | Not applied to |
|---|---|
| the translational component of every candidate | rotation (v0.2) |
| the translational component of every applied action | rendering, latents, binocular integration |
| the action fed to the forward model for anticipation | network capacity, learning rate |

Candidate prediction uses the **effective** action, not a nominal action the body cannot
execute — predicting a movement the body cannot make would teach the forward model a world the
agent does not live in. Nominal and effective are recorded separately whenever they differ, in
the decision log and in the sidecar. The action support and action identity are unchanged; the
scaling is declared in the energy manifest.

What the rule represents, and nothing more: increasing deficit through `h_t`, continuously
attempted movement, progressively weaker translation, and an intact ability to turn and observe
until starvation.

**Fallback reasons are recorded separately** — `bootstrap_no_learned_preference`,
`candidate_values_tied`, `candidate_value_non_finite` — so "has not learned yet" and "the value
head produced garbage" are never the same row in a table. The tie threshold `1e-9` is a
numerical-degeneracy guard, not a policy knob.

---

## 4. O2 — Successful-trajectory credit

**Full-episode Monte Carlo, one bounded backward pass, after the terminal event.**

```
transitions are indexed t = 0, 1, ..., T-1        zero-based, in lived order
the terminal event happens ON transition T-1

FED:      G_t = gamma ** (T - 1 - t) * R_FOOD     so  G_{T-1} = R_FOOD exactly
STARVED:  G_t = R_STARVED = 0.0                   for every t
```

The amendment states the rule one-based as `G_t = gamma**(T-t)`; the two agree under
`t_zero_based = t_one_based - 1`, and a test pins both endpoint values and the equivalence so
an off-by-one cannot drift.

| Requirement | How it holds |
|---|---|
| only the lived episode is stored | `EpisodeBuffer` clears at every boundary and `close()` empties it |
| no god's-eye field in the payload | `LivedTransition` has six fields; `assert_payload_clean` refuses 24 named privileged fields |
| no future information in action selection | the value head is **read** during the bout and **written** only after the terminal verdict; the parameter hash does not move mid-episode |
| exactly one pass | `BACKWARD_PASSES_PER_EPISODE = 1`, `MULTI_PASS_REPLAY = False`, asserted |
| optimizer lineage unchanged | same `AdamW`, same `1e-4` derived rate, same weight decay, same clip — only the *target* changed |
| earlier food is always worth more | `assert_earlier_is_better` checks **all 192** contact times, not samples |
| the credit path cannot reach the world | `assert_world_free` parses its own source |

The forward predictor keeps its registered causal online update order, one update per
transition. This pass replaces TD(0)-only food credit for the revised protocol.

**The defect this removes, demonstrated rather than asserted.** Under the historical
`r_drive = h_t`, the discounted return from the episode start is `0.95^k · min(1, 0.25 + k/64)`,
which **rises** for `k = 0, 1, 2` and peaks at `k = 3`: feeding immediately was worth strictly
less than feeding on the fourth transition. A test reproduces that non-monotonicity from the
historical constants and confirms the revised rule has no such region.

---

## 5. O3, O4 — Natural bootstrap

| Item | Value |
|---|---|
| Minimum natural `FED` events | **16** |
| Hard cap | **128** episodes |
| Policy | the registered non-directional patrol |
| Learns from lived trajectories | yes |
| Actions depend on learned food direction | **no** |
| Consumes learned episodes | **no** |

Stopping rule, with no third option: stop when the 16th natural `FED` completes → `READY`;
reach episode 128 without them → `INVALID_INSUFFICIENT_NATURAL_EXPOSURE`.

`INVALID` is not a result. It states that the job never entered the regime the experiment is
about, and its record says so in its own body: *"must not be reported as failed learning"*, with
`threshold_lowered: false` and `cap_raised: false`. Forbidden responses are enumerated in the
manifest — lower the minimum, raise the cap, enlarge the source, curate placements, force a
contact.

A forced outcome reaching the natural bootstrap raises. Forced `FED` and forced `STARVED`
fixtures are permitted only in the `non_scientific_smoke` and `test` namespaces, and
`assert_forced_outcome_allowed` refuses them everywhere else by record kind.

Layouts are visited round-robin — a spreading rule that consults no outcome, so exposure is not
concentrated in whichever world happens to be easiest.

**The revised exposure guard must later verify this design under episode-varying placement.**
The historical `0.2393` was measured under layout-invariant placement, a different episode
contract and no translation scaling; it is not a property of this world and is used in the
workload only as an explicitly labelled contrast.

---

## 6. O5, O6 — Food identity and placement

### 6.1 The key

```
food: (data_namespace, role, world_seed, layout_id, episode)
```

| Contains | Excludes |
|---|---|
| the new data namespace | experimental condition |
| role | learned model seed |
| paired **world seed** | current weights |
| layout id | learned metrics |
| **episode index** | FOV state, candidate action, policy output |

`seed_key` **raises** on a forbidden component rather than silently producing a different
number, and `assert_food_key_excludes_condition` proves the refusal by attempted construction.
For a given `(role, world_seed, layout, episode)` every condition receives the same physical
placement; across episode indices the position varies.

**world_seed versus model seed.** A job is one `(condition, seed)`. As the *world seed* that
value selects the physical schedule every condition shares; as the *model seed* it initializes
learned parameters. Only the world seed reaches `food`, `episode`, `policy` and `evaluation`;
only the model identity reaches `init`.

### 6.2 Legality

The existing geometry and clearance rules are reused verbatim: one opaque non-collidable 12-gon
of radius **1.8**, wall margin 0.5, boundary band 2.0, surface clearance 0.25, ordinary
first-person rendering, ordinary contact test `hypot ≤ body_radius + food_radius`. No maze
solver and no curriculum was introduced.

Added minimum guarantees:

* no food–body overlap at episode start, and **no initial contact** — a minimum separation of
  `body_radius + food_radius + 0.5`, so a bout never begins already solved;
* the sampled centre lies in legal free space;
* deterministic, bounded resampling; the **resample count is recorded** in the sidecar;
* geometric reachability is checked at 32 bearings on the contact circle. A placement the body
  provably could not touch raises `UnreachableFoodError` and **stops the pipeline** — it is
  reported, never resampled into something friendlier and never handed an oracle;
* **no visibility or FOV criterion of any kind.** A test greps the placement module for
  `sample_binocular`, `EyePercept`, `encoded_aperture` and `field_of_view` and requires their
  absence, because placing food where the agent is about to look is a directional cue delivered
  through the world.

Evaluation placements are disjoint from training placements, and evaluation layouts are disjoint
from training layouts; `assert_roles_disjoint` enforces both.

---

## 7. O9 — Phase counts

| Phase | Count | Note |
|---|---|---|
| Bootstrap | ≤ **128** episodes | before the learned phase; **not** part of the 256 |
| Learned | exactly **256** episodes | 8 training layouts × 32 |
| Passive checkpoints | at learned episodes **64, 128, 192, 256** | |
| Final evaluation | **128** episodes | 8 evaluation layouts × 16 |
| Consolidation | **0** | |

Checkpoints refer only to **learned** episodes; bootstrap episodes are recorded separately and
consume none of the 256.

---

## 8. O10 — Evaluation

| Setting | Value |
|---|---|
| External exploration | `epsilon_external = 0.0` |
| Weights | frozen (`freeze()` — eval mode, `requires_grad_(False)`, verified by hash) |
| Value / predictor / integrator updates | **0** |
| Patrol fallback | may still operate on a tie or a non-finite value |
| Patrol stochasticity | drawn from the `evaluation` domain, fixed in the manifest |
| Fallback invocation | reported per episode and in aggregate |

> A policy that depends almost entirely on fallback has not demonstrated learned foraging.

The fallback rate is reported alongside every success rate for exactly that reason.

---

## 9. O8 (construction half) — the causal hunger diagnostic

Implemented as a **diagnostic**, not a pass/fail claim. Every artifact carries
`EXPLORATORY_DIAGNOSTIC_ONLY` and `verdict: null`.

* Beliefs are taken from **causal lived trajectories** — states the agent actually reached by
  acting, never synthesized states it never occupied.
* Belief and the candidate action set are held **fixed**.
* Only hunger varies, between `0.25` and `0.75`. A bout traverses `h ∈ [0.25, 1.0]`, so both
  values are interpolations inside the trained support; a value outside it raises.
* Reported: candidate values, selected action, action-value margin, value ranking, and fallback
  invocation at each level.
* **Candidates are never labelled using food coordinates.** A sample carrying
  `agent_food_bearing`, `food_position` or any of six other named fields raises.

**No success threshold is defined here.** That is open decision O8 and it must be preregistered
before any formal interpretation. A non-zero selection-change rate is evidence that the hunger
coordinate is not being ignored by the value head — not evidence that hunger causes search.

---

## 10. Consolidation is out of the formal path

* The revised runner **never** calls the stable/plastic accept-reject mechanism.
  `assert_no_consolidation_path` parses the runner's source, and a test walks the parsed import
  graph of the runner, the agent, the episodes, the checkpoints and the bootstrap modules and
  requires that no imported name contains `consolidation`.
* The historical code and reports are **not deleted**. `phase3f_consolidation.py`, the committed
  smoke records, and the historical protocol and contract sections remain exactly as they were,
  and a test asserts `Consolidator` and `decide` still exist.
* Passive checkpoints save state only. `assert_passive` parses the checkpoint module and refuses
  the identifiers `load_state_dict`, `accept`, `reject`, `restore`, `rollback`, `consolidate`,
  `Consolidator`, `propose`, `select_best` and `prefer`.

That guard is load-bearing rather than decorative: it fired during implementation on a
`verify_reload` helper that loaded a state dictionary into a throwaway twin. The verifier was
moved to `phase3f_energy_run.verify_checkpoint_reload` rather than the guard being relaxed, so
the checkpoint module genuinely contains no weight-writing call.

**Checkpoint identity** binds the revised protocol, the data namespace, the perception lineage
namespace, the energy contract hash, the food schedule hash, the credit rule, the condition, the
integrator family, the stateless flag, the belief width, the world seed, the model seed, the
learned-episode count and the module state hashes. A historical checkpoint is refused under the
revised identity by name, and a revised checkpoint is refused under a superseded protocol
version, a superseded namespace or the historical credit rule.

---

## 11. O11 — Workload

Regenerated from executable configuration by `phase3f_energy_workload.workload()`. It reports
separately: maximum and expected bootstrap episodes, 256 learned, 128 final-evaluation, `FED`
and `STARVED` Monte Carlo value updates, forward-model updates, encoder calls by condition,
candidate evaluations, passive checkpoint operations, the local-smoke workload, the
local-natural-probe workload and the full proposed campaign.

**Consolidation is reported as an explicit zero**, not omitted — an absent row reads as an
oversight, an explicit zero reads as a decision. `assert_no_consolidation` checks it.

The expected bootstrap length needs a per-episode feeding rate measured under **this** design.
None exists yet, so it is reported as `null` unless a rate is supplied, and it is labelled with
the rate it came from. The record states in its own body that it authorizes nothing:
`authorizes_formal_campaign: false`.

---

## 12. Controls, unchanged

| Condition | What it isolates |
|---|---|
| `hunger_two_eye_integrated` | recurrent two-eye integration — the condition under test |
| `hunger_two_eye_stateless_capacity_matched` | temporal persistence, and nothing else |
| `hunger_single_eye_integrated` | one eye; capacity-matched, coverage deliberately not |
| `random_walk_baseline` | the unchanged patrol, same worlds, seeds and food schedule |

4 conditions × 4 seeds = 16 jobs, unchanged. The full-strip lineage and the 2026-08-17
capacity-matched stateless correction are carried forward intact. Every condition receives paired
physical worlds and paired food schedules.

---

## 13. Running it

```bash
cd v0_2
python tools/run_phase_3f_energy.py verify        # identity, gates, firewalls, decisions
python tools/run_phase_3f_energy.py manifests     # write every durable declaration
python tools/run_phase_3f_energy.py workload      # registered counts, read-only
python tools/run_phase_3f_energy.py smoke         # ENGINEERING plumbing, forced fixtures
python tools/run_phase_3f_energy.py local-probe   # NON-SCIENTIFIC bounded natural probe
python tools/run_phase_3f_energy.py status        # revalidate durable artifacts

python tools/run_phase_3f_energy.py campaign      # REFUSES, exit 2, and says why
```

**No scientific value is a CLI flag.** The whole accepted flag set is
`{-h, --help, --encoder, --out-dir}`, asserted by a test. There is deliberately no
`--condition`, `--seed`, `--episodes`, `--horizon`, `--radius`, `--epsilon`, `--lr`, `--gamma`
or `--token`. There is no `--token` in particular because no token exists, and offering one
would suggest the gate is a credential problem rather than a scientific one.

`--encoder fixture` runs an infrastructure-only rehearsal; nothing computed that way is a
scientific result.

---

## 14. Authorization

`authorize_formal` raises `FormalAuthorizationBlocked` for **every** input. The
unresolved-decision check runs **before** the token is examined, which is the point: a formal
campaign is blocked by the state of the science, not by a missing credential.

Probed and refused, in a committed report: `None`, `""`, the historical confirmation token, and
an arbitrary string.

| Open decision | Why it blocks |
|---|---|
| **O7** | formal success thresholds for every test of amendment §3.3 are not preregistered |
| **O8** | the causal hunger probe has no acceptance threshold |

Resolving them is a separate, explicitly authorized task, and it must also create a new
executable protocol identity.

---

## 15. What this protocol does not do

* It authorizes **no** formal campaign, and no formal job.
* It opens **no** sealed confirmatory layout and **no** consolidation layout.
* It does **not** re-run or modify Step Zero — the perceptual lineage is byte-identical and the
  committed record stays valid.
* It does **not** carry the historical exposure-guard result forward as valid for the new food
  schedule.
* It changes **no** historical module, test, artifact or result.
* It creates **no** Colab notebook.
