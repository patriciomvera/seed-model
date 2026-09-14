# V0.2 — Phase 3-F Amendment: Energy-Bounded Foraging

**Status:** `EXPLORATORY SCIENTIFIC AMENDMENT — authorizes no formal run.`

> **2026-08-22, appended:** the minimal implementation of this design was separately
> authorized and now exists as `swm-p3f-0.3-energy-foraging-exploratory`
> ([`V0_2_PHASE_3F_ENERGY_FORAGING_PROTOCOL.md`](V0_2_PHASE_3F_ENERGY_FORAGING_PROTOCOL.md)).
> Nine open decisions were resolved there and are recorded in §15.2; **O7** and the
> acceptance-threshold half of **O8** remain open (§15.3), and while they do, formal
> authorization is mechanically impossible. The body of this amendment below is unchanged
> except for the register in §15 and the pointers into it.

**Date:** 2026-08-22 · **Phase id:** `phase_3f_hunger_driven_v1` (retained) ·
**Arm:** `v02_binocular`

**Supersedes for the purpose of formal execution:**
[`V0_2_PHASE_3F_HUNGER_DRIVEN_PROTOCOL.md`](V0_2_PHASE_3F_HUNGER_DRIVEN_PROTOCOL.md)
(`swm-p3f-0.2-exploratory`).
**Amends, without erasing:** [`V0_2_PHASE_3F_HUNGER_DRIVEN_CONTRACT.md`](V0_2_PHASE_3F_HUNGER_DRIVEN_CONTRACT.md).

---

## 0. How to read this document

Four kinds of statement appear here and are never conflated. Every claim below carries one of
these labels, explicitly or by the section it sits in.

| Label | Meaning |
|---|---|
| **INHERITED FACT** | A property of the repository as it stands at commit `37086c6`, read out of the code or a committed artifact and reproduced here without change. Verified, not asserted. |
| **FROZEN** | A design decision this amendment fixes. A later implementation may not reopen it without a further amendment. |
| **DEFERRED / OPEN** | A decision this amendment deliberately does **not** make. Registered in §15. Nine were resolved under explicit authorization on 2026-08-22 (§15.2); the two that remain (§15.3) require Pato's approval before any formal interpretation. |
| **INTERPRETATION** | A reading, a rationale, or a biological analogy. It is never evidence and never authorizes a mechanism. |

This document contains **no implementation code, no pseudocode, no test, no manifest and no
result**. It is sufficient, on its own, to write a later implementation prompt: nothing here
depends on reconstruction from conversation history.

---

## 1. Status and authority

### 1.1 What this amendment is

Phase 3-F was contracted (2026-08-16) and protocolled (2026-08-16, amended 2026-08-17) as a
**hunger-reward** experiment with a **stable/plastic consolidation** mechanism. This amendment
reframes it as an **energy-bounded foraging** experiment. The reframing is scientific, not
cosmetic: it changes the terminal structure of an episode, the teaching signal, the credit
assignment, the food-placement law, and it removes consolidation from the formal path.

* This amendment is **exploratory and pre-implementation**.
* **No formal campaign is authorized by it.** It authorizes a design, and a later, separately
  authorized implementation task.
* It **starts no code**, modifies no module, and changes no committed scientific artifact.

### 1.2 Historical identities, and why they no longer authorize a formal run

The identities below are **historically valid** and are preserved exactly. Nothing recorded
under them is retroactively invalidated, relabelled or repaired. They are, from this date,
**not an authorization for a Phase 3-F formal run**.

| Identity | Value | Status |
|---|---|---|
| Protocol version | `swm-p3f-0.2-exploratory` | historically valid; **superseded for formal execution** |
| Protocol SHA-256 | `db712099911d115026c6c6771f21ae4f16f957a29d42002890f099114fc25307` | historically valid; **no longer authorizes** |
| Campaign SHA-256 | `692bd5d08b3f282f88e03c4abbe03cf22c21ddd25a795bf693e99caac44eb17e` | historically valid; **no longer authorizes** |
| Data namespace | `swm-p3f-0.1-exploratory` | frozen and **unchanged**; see §1.4 |

**Why the authorization is revoked, stated mechanically rather than rhetorically.** A Phase
3-F formal job requires four things at once: the confirmation token, a **matching protocol
hash**, a passing Step Zero record and a passing exposure guard
([`V0_2_PHASE_3F_HUNGER_DRIVEN_PROTOCOL.md`](V0_2_PHASE_3F_HUNGER_DRIVEN_PROTOCOL.md) §13).
The protocol hash is computed live from the protocol file at authorization time. This
amendment adds a pointer to that file, so the live hash no longer equals
`db712099911d115026c6c6771f21ae4f16f957a29d42002890f099114fc25307`, and a formal job
authorized against the recorded hash now fails by construction rather than by convention.

That is the bookkeeping consequence. The **scientific** reason is prior to it: the previous
protocol resolves an episode's terminal structure, its teaching signal, its credit-assignment
rule, its food-placement law and its consolidation cadence in ways this amendment supersedes.
Executing it would produce a result answering the previous question, not this one.

### 1.3 New identities are created later, not here

New **executable** protocol, campaign and checkpoint identities must be created during the
later implementation task, not in this document. Specifically deferred to that task:

* a new protocol version string succeeding `swm-p3f-0.2-exploratory`;
* a recomputed protocol SHA-256 over the revised executable protocol;
* a recomputed campaign SHA-256;
* an extended checkpoint identity binding, at minimum, the revised episode contract, the
  revised teaching signal and the revised credit-assignment rule, so that a checkpoint
  produced under the hunger-reward design can never be silently reinterpreted as a
  foraging-design checkpoint.

No artifact may claim compatibility with both the superseded and the revised campaign
identities.

### 1.4 What this amendment does **not** change

* **The full-strip perception finding stands.** Step Zero's result — that frozen encoder
  weights do not make latents comparable when preprocessing changes, and that the uniformly
  processed `full_strip_v1` pipeline encodes each eye's full 120° including bearing 0° and the
  60° binocular overlap — is untouched and remains valid.
* **The frozen encoder weights and the full-strip perception pipeline are not changed by this
  amendment.** Perception manifests `a1c137fa…` (selected) and `650a0678…` (legacy), the
  lineage id `1d361fcf999b729c…`, the encoder checksum and `step_zero.json`
  `7bbed85d2ce9971b…` are carried forward unchanged.
* **The data namespace `swm-p3f-0.1-exploratory` stays frozen.** It seeds the RNG domains and
  names the perceptual lineage; it identifies the pixels the agent sees, which this amendment
  does not touch. Folding a scientific revision into it would move every world for no
  scientific reason — the same argument the 2026-08-17 amendment made, and this one inherits
  it.
* **The binocular contract, the morphology, and the fusion-after-encoding boundary** are
  inherited unchanged.

### 1.5 The exposure guard cannot be carried forward automatically

**INHERITED FACT.** `exposure_guard.json` records a **PASS** at ladder rung 4: horizon 192,
food radius 1.8, per-episode contact rate `0.239257812` with Wilson 95% interval
`[0.221280, 0.258212]` over 490 contacts in 2,048 episodes, median 31 transitions to first
contact, 32 of 32 `(layout, seed)` cells with at least one contact, and 226.59 expected
resolutions in the registered training exposure — measured under the unchanged
`policy.random_walk_action`, with food placed once per layout.

**FROZEN.** That record **may not be carried forward by assertion** into the revised design.
Two of its domain assumptions change:

1. **Food placement varies per episode** (§10), so the guard's per-layout placement no longer
   describes the sampled worlds.
2. **Episode dynamics change** (§4, §5): every episode now terminates in `FED` or `STARVED`,
   with no neutral truncation.

The measured rate `0.2393` therefore remains a valid measurement **of the superseded
configuration**, and a legitimate source of transparent arithmetic (§9.4), but it is not a
property of the revised one.

**FROZEN.** The exposure guard must be **rerun** under the revised episode and placement
schedule. It must **not** be rewritten retroactively, and its previous record must not be
edited, relabelled, or reinterpreted as though it had measured the new domain. The old record
stays in the repository as the record of what was measured, under the configuration in which
it was measured.

---

## 2. Scientific reframing

### 2.1 Six distinct things the word "hunger" was doing at once

The previous design used one scalar, `h_t`, as a need state, a clock, a reward magnitude and a
termination-adjacent quantity. The revised design separates the following, and the separation
is the substance of the amendment.

| Term | Definition in this program | Where it lives |
|---|---|---|
| **Energy** | An internal bodily resource, `E_t ∈ [0, 1]`, consumed by living and restored by feeding. Its exhaustion ends the bout. | The agent's own body; a scalar available to the drive-value system |
| **Hunger** | Energy **deficit**: `h_t = 1 − E_t`. Not an independent state — a readout of energy. | Derived, not separately integrated |
| **Search** | Behavior **caused** by an unresolved deficit: movement that occurs because energy is being consumed and has not been restored. | Learned policy, plus a non-directional fallback (§7.2) |
| **Feeding** | Energy **restoration** on physical contact with food. A change of bodily state. | World physics, in the god's-eye sidecar |
| **Hedonic pulse** | A short, constant **teaching** signal emitted once at feeding. Not the energy change; a salience marker attached to it. | The learning path, one transition only |
| **Memory** | The **persistence of successful experience in learned parameters** — the durable trace that makes the next bout more likely to succeed. | Predictor, integrator and drive-value weights |

**INTERPRETATION.** These are functional roles, not psychological states. "Hedonic" names a
short high-salience teaching event, in the naming discipline of [`INSTINCT.md`](../../INSTINCT.md);
it is not a claim about pleasure. See §14.

### 2.2 What the previous implementation did and did not establish

**INHERITED FACT.** The previous implementation genuinely represented (a) hunger as a bounded
interoceptive scalar supplied to the integrator and the value head, and (b) food contact as
the only event that lowers it. `phase3f_hunger.py` imports no world, no geometry, no food
module and no perception, and that structural absence is a real Gate 2 guarantee.

**INTERPRETATION.** What it did **not** yet establish is the complete causal chain:

```
energy deficit  ->  search  ->  feeding  ->  remembered successful trajectory
```

Each arrow was weak or absent in a specific, nameable way.

* `energy deficit -> search`. Hunger was an **input**, not a **cause**. Nothing in the previous
  design required unresolved deficit to change what the agent does; a policy that ignored the
  hunger coordinate entirely was permitted and unmeasured, because no causal probe existed to
  detect the difference.
* `search -> feeding`. Feeding **ended** the episode and was the only positive event, but the
  world imposed no consequence for failing to feed. An unresolved episode simply stopped at the
  horizon and, under the inherited TD rule, bootstrapped normally. Not eating was not a
  failure — it was a non-event.
* `feeding -> remembered successful trajectory`. TD(0) with **no replay** propagates the
  terminal signal exactly one transition backward per experienced transition. The successful
  trajectory that produced the feeding event was consumed once, in order, and discarded. The
  event was real; the memory of the route to it was not durably formed within the episode that
  produced it.

The revised design addresses each arrow explicitly: §5 makes deficit terminal, §7 makes search
the fallback behavior rather than the absence of behavior, §8 makes the lived successful
trajectory the unit of learning, and §12.2 requires a causal probe for the first arrow.

---

## 3. Operational hypothesis

### 3.1 The central question

> Can an agent learn, from its own binocular perception and its own energetic state, that
> reaching food is necessary for survival, and progressively become more successful and more
> efficient at finding it — without ever receiving food coordinates, distance, bearing, a
> chemical gradient, or any other privileged directional signal?

### 3.2 "Understanding food" is defined behaviorally, or not at all

**FROZEN.** In Phase 3-F, the phrase *"the agent understands that food matters"* has exactly
one permitted meaning:

> Under an energy-bounded episodic foraging contract, and with no privileged directional
> information, the agent's probability of reaching food before energy exhaustion, and its
> efficiency in doing so, increase with experience, in a way the registered controls do not
> explain.

It is an operational behavioral claim. It is **not** a claim about semantics, representational
content, awareness, or what the agent "knows about" food. §14 states the prohibitions.

### 3.3 Accidental contact is not evidence

**FROZEN.** Because the world guarantees a reachable source and the bounded random walk
contacts it at a measurable rate, **a nonzero feeding rate is not evidence of anything**. The
eventual executable protocol must test, at minimum, all six of the following. Any one alone is
insufficient.

| # | Test | What it rules out |
|---|---|---|
| 1 | **Feeding success increases across learning** — the `FED` fraction rises across preregistered chronological blocks | A static policy that happens to feed sometimes |
| 2 | **Capped time-to-food decreases** — with `STARVED` episodes assigned the full horizon | Improvement measured only on episodes that happened to succeed |
| 3 | **Improvement over the random walk** — same worlds, seeds and food schedule | The world simply being easy |
| 4 | **Advantage over the capacity-matched stateless two-eye control** | Parameter count, and instantaneous fusion, explaining the result |
| 5 | **Generalization to held-out layouts and held-out food placements** | Memorization of specific worlds or specific source positions |
| 6 | **A causal hunger intervention** changes the relative preference for food-predictive actions | Hunger being an unused input — the `energy deficit -> search` arrow being absent |

**FROZEN.** Test 2 alone is explicitly insufficient; §12.3 states why.

---

## 4. The episode is a foraging bout

### 4.1 Vocabulary

**FROZEN.** The unit of experience is an **episode**: one foraging bout. The word "epoch" is
not used for it anywhere in Phase 3-F. "Epoch" names a pass over a dataset, and this phase has
no dataset; using it for a lived bout would import the wrong unit of analysis.

### 4.2 Exactly two terminal outcomes

**FROZEN.** Every episode ends in exactly one of two scientific outcomes:

| Outcome | Condition | Meaning |
|---|---|---|
| `FED` | Physical food contact occurs before energy exhaustion | The **only** successful terminal event |
| `STARVED` | Energy reaches zero without food contact | The failed terminal event |

**FROZEN.** There is **no neutral timeout**. This supersedes the inherited outcome pair
`OUTCOME_RESOLVED` / `OUTCOME_TRUNCATED`, under which reaching the horizon was neither success
nor failure and bootstrapped normally, so that — in the inherited protocol's own words — "the
horizon never teaches the agent that time itself is fatal."

**INTERPRETATION.** That inherited property was correct for the question the inherited design
asked, and is wrong for this one. In an energy-bounded foraging experiment, running out of
energy *is* the failure the organism is bounded by, and a learner taught otherwise is being
taught that starvation costs nothing.

### 4.3 What terminates, and what persists

**FROZEN.**

* Food contact terminates the episode **successfully**. There is no continued foraging after
  feeding within the same bout.
* Energy exhaustion terminates it **unsuccessfully**.
* **Post-feeding satiety dynamics and continued life after eating are deferred** to a later
  continuous-homeostasis experiment. Phase 3-F models no satiety curve, no second meal and no
  lifetime.
* **Learned parameters persist across episodes.** They are the only thing that does.
* **Temporary episode memory does not persist across episodes** — the recurrent belief is
  zeroed at the episode boundary — except through (a) authorized learning updates and (b)
  passive checkpoints (§11.4).

**INTERPRETATION.** The episodic bout is a deliberate simplification and is recorded as one. An
organism that dies once per failed meal and is restored intact is not a homeostatic organism;
it is an experimental preparation for asking whether one bout teaches the next.

---

## 5. Energy dynamics

### 5.1 The inherited hunger arithmetic, recorded exactly

**INHERITED FACT**, read from `phase3f_config.py`, `phase3f_hunger.py` and the committed
artifacts:

| Property | Inherited value |
|---|---|
| `HUNGER_INITIAL` (`h_0`) | `0.25` |
| `HUNGER_INCREMENT` per ordinary transition | `1/64` |
| Transitions from `h_0` to saturation | `(1 − 0.25) / (1/64) = 48` |
| Episode horizon (guard rung 4) | `192` transitions |
| `HUNGER_ON_RESOLUTION` | `0.0` — contact resets hunger to zero |
| Teaching signal | `r_drive_t = max(0, h_t − h_{t+1})` |
| Consequence | The food-linked reward **grows with pre-contact hunger**: on contact `h_{t+1} = 0`, so `r_drive = h_t` |
| Mortality | `AGENT_PERISHES_ON_UNRESOLVED_HUNGER = False` |

**INTERPRETATION.** Hunger therefore saturates at transition 48 of a 192-transition horizon:
for **75% of the episode** the interoceptive scalar is pinned at `1.0`, carries no information
about elapsed time or remaining opportunity, and pays exactly zero. A saturated agent's
"hunger" input is a constant.

### 5.2 The proposed energetic contract

**FROZEN** for the revised exploratory design:

```
E_t ∈ [0, 1]                      energy: an internal bodily resource
E_0 = 0.75                        initial energy

h_t = 1 − E_t                     hunger is energy deficit, not an independent state
h_0 = 0.25                        (numerically unchanged from the inherited initial hunger)

non-resolving transition:
    E_{t+1} = max(0, E_t − 1/256)

with horizon H = 192:
    E_192 = 0.75 − 192/256 = 0.75 − 0.75 = 0
    h_192 = 1.0
```

Energy reaches exactly zero at the end of the registered horizon, and hunger reaches exactly
`1.0` there and **nowhere earlier**.

### 5.3 Decisions frozen with the energy contract

**FROZEN.**

1. **Metabolic cost is constant and action-independent** in Phase 3-F. Every non-resolving
   transition costs `1/256` of energy regardless of what the agent did.
2. **Moving and turning do not yet have different energy costs.** Differential locomotion costs
   are deferred.
3. **Rationale, recorded because it is load-bearing:** an action-dependent metabolic cost under
   which standing still is cheapest teaches immobility as an energy-saving shortcut. An agent
   that learned to stop moving would conserve energy well and never eat. Phase 3-F is not yet
   equipped to distinguish that failure mode from a competence, so it removes the incentive
   rather than measuring around it.
4. **Hunger does not saturate before the end of the episode.** This is the arithmetic
   difference from the inherited design — 48 transitions to saturation versus 192 — and it is
   the reason for `1/256`: the interoceptive scalar stays informative for the whole bout, so it
   can carry *how much opportunity remains* rather than pinning at a constant.
5. **Energy and hunger are internal scalars** available to the drive-value system, exactly as
   the inherited hunger scalar was. Because `h_t = 1 − E_t`, they are one degree of freedom;
   whether both or only one is presented to the learner changes no information content and is
   an implementation detail.
6. **No world coordinate and no target property may enter the energy/hunger module.** The
   inherited structural guarantee is retained verbatim: the module imports no world, no
   geometry, no food module and no perception, and it consumes the agent's own scalar state
   plus one boolean contact verdict computed by world physics.

### 5.4 Exact causal ordering of a transition

**FROZEN.** Every transition proceeds in exactly this order:

```
1.  Observe the current binocular state and the current energy.
2.  Select an action, causally, from currently available information only.
3.  Apply motion and collision mechanics.
4.  Render and encode the resulting observation.
5.  Test physical food contact.
6.  If contact occurred:
        emit FED
        restore energy to 1.0 in the terminal record
        emit the food teaching signal
        terminate the episode
7.  Otherwise, apply metabolic depletion:  E <- max(0, E − 1/256)
8.  If energy reached zero:
        emit STARVED
        terminate the episode
9.  Otherwise, continue.
```

**FROZEN, stated separately because it is the ordering's only subtle consequence:** a contact
achieved on the **final available transition** counts as `FED`, because physical contact is
tested at step 5, before the starvation update at step 7. The agent that reaches food on its
last step has eaten; it has not starved on the doorstep.

**FROZEN.** This ordering must become a **later executable test**, in the discipline of the
inherited causal-loop state machine and its ordering proof. It is recorded here as a
requirement on the implementation, and is not implemented here.

---

## 6. Food consequence and the teaching signal

### 6.1 What is replaced, and the numerical defect that motivates it

**FROZEN.** The inherited formulation `r_drive_t = max(0, h_t − h_{t+1})` is **replaced** for
the revised protocol. The rectification correction of contract §21.1 remains historically
correct and is not reversed; the whole difference-of-hunger construction is superseded.

**INTERPRETATION — the defect, stated numerically.** Under the inherited rule the reward for
the same physical act — reaching food — is `h_t`, which grows with how long the agent waited:
`0.25` at the first transition, and `1.0` from transition 48 onward. Discounting at `γ = 0.95`
does not fully cancel this. The discounted return from the episode start for feeding on
transition `t` is `0.95^(t−1) · min(1, 0.25 + (t−1)/64)`:

| contact transition `t` | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| discounted return | `0.250000` | `0.252344` | `0.253828` | `0.254533` | `0.254533` |

The return **rises** for `t = 1, 2, 3` and peaks at `t = 4`. Feeding immediately is worth
strictly less than feeding on the fourth transition. The effect is small, and it has exactly
the wrong sign: the reward structure pays a premium for delay in the regime where efficiency is
being measured.

### 6.2 What replaces it

**FROZEN.**

* **Food contact restores energy to `1.0`** in the terminal record.
* **Food contact emits one constant hedonic/teaching pulse:**

  ```
  r_food = 1.0
  ```

* **The pulse exists for one transition only.** It is not a state, not a decaying trace, and
  not a per-step bonus.
* **`STARVED` has terminal target `0.0`.**
* **Ordinary non-contact transitions carry no food reward.** There is no per-step penalty for
  being hungry, no proximity bonus, and no shaping term of any kind.
* **Reward magnitude must not increase merely because the agent waited longer before eating.**
  The pulse is constant precisely so that waiting is never rewarded.

**FROZEN — the monotonicity property.** With fixed `γ = 0.95` and a constant pulse, the
discounted return from the episode start for feeding on transition `t` is exactly `0.95^(t−1)`,
which is **strictly decreasing in `t`** across the whole horizon: `1.0` at `t = 1`, `0.95` at
`t = 2`, and `5.562 × 10⁻⁵` at `t = 192`. Earlier feeding always has a larger discounted return
than later feeding.

**FROZEN.** A **future executable monotonicity guard** must assert this over **every possible
contact time from step 1 through step 192**, not at sampled points. A design in which delay
pays must fail the test suite rather than be caught by reading.

### 6.3 Three consequences of eating, kept separate

**FROZEN.** These three are distinct and are never summed, conflated, or reported as one
quantity:

| Consequence | What it is | Where it acts |
|---|---|---|
| **Energy restoration** | `E <- 1.0` | The bodily state, in the terminal record |
| **The constant pulse** | `r_food = 1.0`, one transition | The salience / teaching path |
| **The learned weight change** | The parameter update the pulse and the trajectory produce | Durable memory (§8) |

**INTERPRETATION.** Separating them is what makes the causal claim inspectable. The body's
state change, the teaching event, and the durable trace are three different things, and a
result that cannot say which of them moved cannot say what was learned.

---

## 7. Search without privileged direction

### 7.1 Biological inspiration, and its exact status

**INTERPRETATION — none of this section is evidence.** These are design inspirations. Phase 3-F
makes no claim of biological equivalence, and no mechanism below is justified by the fact that
an organism does something similar (§14).

* **Neutrophil chemotaxis and phagocytosis** supply the sequence
  `patrol -> signal-guided persistence / reorientation -> contact -> engulfment`. The relevant
  structural feature is that the cell does not possess the target's coordinates; it possesses a
  locally sensed condition and a rule for what to do when that condition changes.
* ***Dictyostelium discoideum*** is the closer feeding analogy, because it **chases bacteria by
  chemotaxis and consumes them through phagocytosis** — search driven by nutritional need and
  resolved by physical engulfment, rather than an immune response.
* **Bacterial run-and-tumble** supplies the minimal search principle: **persist when sensed
  conditions improve, and reorient when they do not.** It is minimal in exactly the way this
  phase needs — it requires no map, no target vector, and no memory of position.

**References.**

* Berg, H. C. and Brown, D. A. (1972). *Chemotaxis in Escherichia coli analysed by
  three-dimensional tracking.* **Nature** 239, 500–504.
  DOI: [`10.1038/239500a0`](https://doi.org/10.1038/239500a0)
* Foxman, E. F., Campbell, J. J. and Butcher, E. C. (1997). *Multistep Navigation and the
  Combinatorial Control of Leukocyte Chemotaxis.* **Journal of Cell Biology** 139(5),
  1349–1360.
* Afonso, P. V., Janka-Junttila, M., Lee, Y. J., McCann, C. P., Oliver, C. M., Aamer, K. A.,
  Losert, W., Cicerone, M. T. and Parent, C. A. (2012). *LTB4 Is a Signal-Relay Molecule during
  Neutrophil Chemotaxis.* **Developmental Cell** 22(5), 1079–1091.
  DOI: [`10.1016/j.devcel.2012.02.003`](https://doi.org/10.1016/j.devcel.2012.02.003)
* Xu, X., Pan, M. and Jin, T. (2021). *How Phagocytes Acquired the Capability of Hunting and
  Removing Pathogens From a Human Body: Lessons Learned From Chemotaxis and Phagocytosis of
  Dictyostelium discoideum.* **Frontiers in Cell and Developmental Biology** 9, 724940.
  DOI: [`10.3389/fcell.2021.724940`](https://doi.org/10.3389/fcell.2021.724940)

### 7.2 The constraint the analogy must not be used to breach

**FROZEN.** The chemotactic analogy inspires a **behavioral rule**, never a **sensor**.
Specifically, Phase 3-F must **not** add:

* a chemical field or scent gradient of any kind;
* a scent sensor, or any sensor whose reading is a function of distance to food;
* a target vector, distance, bearing or heading hint;
* a food detector, food identity, `kind` label or privileged marker;
* a goal coordinate, waypoint, route or shortest-path hint;
* any "getting warmer" or approach-progress signal, in any units, at any timescale.

This restates and does **not** weaken contract §3.1. The inherited forbidden-input list carries
forward in full.

**FROZEN.**

* **Food remains available only through ordinary first-person perception and physical
  contact.** It occludes rays and is rendered into the same horizon strip as everything else;
  it is distinguishable only by the sensory consequences of its geometry and by the later fact
  that contact restores energy.
* **The binocular integrator must remain scientifically relevant.** A revised design in which
  the perceptual pathway is bypassed — for example, one in which an internal-state heuristic
  alone determines behavior — would answer a different question and is not authorized.
* **When no learned food-predictive preference exists, the agent must fall back to
  non-directional patrol**, never to immobility. A learner with no useful value estimate must
  keep moving through the world; an agent that stops moving accumulates no experience and
  starves deterministically.

### 7.3 The persistence law is an open decision

**DEFERRED / OPEN.** The exact hunger-conditioned persistence / reorientation law is **not
frozen** by this amendment. Its parameters — persistence length, reorientation distribution,
how hunger modulates either, and how the law interacts with the learned value estimate — are
**not invented here**.

Recorded as **open-decision item O1**; resolved 2026-08-22 (§15.2). Claude Code may present bounded alternatives
with their trade-offs; it may not select one.

---

## 8. Successful-trajectory memory

### 8.1 What is retired

**INHERITED FACT.** The current learner is **TD(0)** on `V_drive(b_t, h_t)` with `γ = 0.95`,
`REPLAY = None`, no buffer, no shuffle and no second pass: each update consumes the agent's own
current transition, exactly once, in order.

**FROZEN.** **TD(0)-only credit assignment is retired as sufficient** for the revised formal
design.

**INTERPRETATION.** TD(0) is not wrong; it is slow in exactly the regime this experiment
occupies. A terminal signal propagates one transition per experienced transition, so a route of
length `k` needs on the order of `k` further successes to be valued along its length. With
feeding events that are rare by construction (§9.2), the successful trajectory that produced a
feeding event is consumed once and then gone. The organism ate and did not remember how.

### 8.2 The principle that replaces it

**FROZEN.**

* The agent **may retain the transitions of the episode it is currently living**. That is its
  own lived experience, in order, and nothing else.
* On **`FED`**, **one bounded backward learning pass** may propagate the terminal food return
  through that lived trajectory.
* On **`STARVED`**, the trajectory receives terminal success target **zero**.
* **No invented trajectory, no future observation, no god's-eye state, no target coordinate and
  no validation evidence** may enter the update. The retained transitions are agent-facing
  only: beliefs, the agent's own actions, its own energy/hunger, its own prediction errors.
* This is **experience-triggered learning** — the agent learning from what it just lived — and
  **not an external consolidation campaign** run by the experimenter over auxiliary episodes.
* The **replay count must be bounded and recorded**. "One bounded backward pass per successful
  episode" is a countable quantity and must appear in the workload record and in every result.

### 8.3 The mechanism is an open decision

**DEFERRED / OPEN.** The exact choice among the following is **not made here**:

| Alternative | What it gives | What it costs |
|---|---|---|
| **Full-episode Monte Carlo targets** | Unbiased returns; the whole successful route is valued in one pass; simplest to audit | Highest variance; every state's target depends on the entire remaining bout, so one lucky trajectory moves many estimates |
| **Fixed n-step returns** | A tunable bias/variance position; bounded look-ahead makes the update window explicit and countable | Introduces `n` as a new registered scientific value that must be fixed before any learned-agent metric is seen |
| **Eligibility trace (TD(λ))** | Continuous interpolation between TD(0) and Monte Carlo; propagates credit along the route without storing it explicitly | Introduces `λ`; the trace is stateful and harder to prove causally ordered than an explicit backward pass over a stored list |

All three satisfy §8.2's constraints. They differ in variance, in how many new registered
values they introduce, and in auditability. Recorded as **open-decision item O2**; resolved 2026-08-22 (§15.2). The
choice requires explicit authorization; this document deliberately does not make it.

---

## 9. Natural-exposure bootstrap

### 9.1 Why the guard exists at all

**FROZEN — the interpretive principle.** Successful learning **cannot be interpreted** if the
learner never received enough naturally occurring feeding events. An agent that never ate has
not failed to learn; it was never taught. A null result under insufficient exposure names the
wrong broken link.

### 9.2 The inherited arithmetic

**INHERITED FACT.**

* Measured per-episode contact rate under the unchanged random walk at the selected rung:
  `0.239257812` (≈ `0.2393`), Wilson 95% `[0.2213, 0.2582]`, 490 of 2,048 episodes.
* `BOOTSTRAP_EPISODES_PER_CELL = 8`: the first 8 episodes of every `(layout, seed)` cell are
  pure unchanged random walk, after which the agent selects among candidates at a fixed
  `ε = 0.20`.
* Therefore the learned phase begins with an expected `8 × 0.239257812 = 1.914` natural food
  contacts per cell — approximately **1.9 expected initial food contacts**.

**INTERPRETATION.** Roughly two feeding events is not an exposure budget; it is a coin flip
about whether the learner has ever seen the event it is supposed to learn from. Under TD(0)
with no replay (§8.1), those ~1.9 events also propagate one transition each. The inherited
bootstrap and the inherited credit rule compounded each other's weakness.

### 9.3 What is frozen about the revised bootstrap

**FROZEN.**

* **Initial exploration may not force a resolution.** No episode may be declared `FED` by fiat,
  no agent may be moved toward food, and **food may not be moved toward the agent**.
* **Bootstrap actions must contain no learned and no privileged target direction.** The
  bootstrap is the unchanged random walk, or an equivalently non-directional patrol (§7.2).
* **Physical action trajectories must be paired across experimental conditions** wherever
  pairing is required, so that no condition is handed an easier bootstrap.
* **Bootstrap continues until a preregistered minimum number of natural `FED` events is
  observed, or a hard episode cap is reached** — whichever comes first.
* **Reaching the cap without the minimum exposure invalidates that job** before any scientific
  interpretation. Such a job is reported as exposure-invalid, not as a null result about
  learning.
* **No threshold may be lowered** to make a job pass. This carries the inherited guard
  discipline forward verbatim: the ladder was climbed, no target was ever lowered, and failed
  rungs were retained in the artifact.

### 9.4 Transparent candidate arithmetic — illustrative only

**INTERPRETATION, not a selection.** Using the inherited measured rate `0.2393` purely to make
the shape of the trade-off visible: at that rate a bootstrap of `n` random-walk episodes yields
an expected `0.2393 n` feeding events, so an expected exposure of 8 events needs on the order
of 33 episodes, 16 events on the order of 67, and 32 events on the order of 134 — before
accounting for the fact that a successful episode is short and a starving one runs the full
horizon. These numbers are arithmetic on a **superseded** configuration and are shown only to
indicate the order of magnitude at issue.

**FROZEN.** The exact minimum and the exact hard cap are **not selected here** — open-decision
items **O3** and **O4**; resolved 2026-08-22 (§15.2).

**FROZEN.** The later implementation **must rerun the exposure guard** under the new
episode-varying food schedule and the revised episode dynamics (§1.5) before those values are
fixed. The candidate arithmetic above must be recomputed against the rerun, never carried
forward from the superseded record.

---

## 10. Food placement

### 10.1 What is superseded

**INHERITED FACT.** The `food` RNG domain is keyed on **the layout id and nothing else**
(`FOOD_DEPENDS_ONLY_ON_LAYOUT`), so — in the protocol's own words — "a source sits in the same
place for every role, seed, episode and condition." One source per layout: a 12-gon of radius
1.8 standing in for a disc, non-collidable, placed within `radius + 2.0` of a wall with
`≥ radius + 0.25` surface clearance, the whole source `≥ 0.5` inside the world.

**INTERPRETATION.** Layout-invariant placement was chosen so that no condition could be handed
an easier world — a real and correct concern. Its cost is that "reaching food" and "returning
to the one place in this layout where food always is" are the same behavior, and the experiment
cannot distinguish them. With 8 training layouts, the entire learnable content of the task can
be 8 remembered positions.

### 10.2 What is frozen

**FROZEN.**

1. **Food position must vary across episodes.** Placement that is invariant per layout is
   superseded.
2. **Positions must be determined before learning by a deterministic manifest.** The schedule
   is generated, hashed and committed in advance; it is never sampled at run time from a stream
   that any agent behavior could perturb.
3. **A paired experimental seed must receive the same physical food schedule across
   conditions.** Every condition faces the same worlds, the same start poses and the same
   sequence of food positions.
4. **Condition identity and learned metrics must not influence placement.** No placement key
   may depend on the condition, on any model output, on any contact count, or on any Phase 3-F
   result. This extends the inherited RNG-domain discipline, under which a forbidden key
   component raises rather than silently producing a different number.
5. **Discovery-training, bootstrap, consolidation (if it is ever reintroduced),
   validation-evaluation and the sealed confirmatory role must remain disjoint.** The inherited
   four-role firewall carries forward unchanged, and the placement schedule is partitioned by
   it.
6. **Food must be reachable under ordinary geometry and clearance rules** — the same
   disc-validity test the body's own spawn uses.
7. **Food must never be placed according to the current field of view, the encoded aperture,
   the learned policy, or a predicted path.** Placing food where the agent is about to look is a
   directional cue delivered through the world instead of through the input vector.
8. **Evaluation placements must be unseen during training.** Held-out layouts alone are no
   longer sufficient; held-out **placements** are now part of the generalization claim (§3.3,
   test 5).

### 10.3 What remains open

**DEFERRED / OPEN.** The exact manifest key structure — which of `(layout, role, seed, episode)`
participate, and in what order — and the exact placement constraints (band, clearance, minimum
separation from the start pose, minimum inter-episode displacement) are **not fixed here**.
Open-decision items **O5** and **O6**; resolved 2026-08-22 (§15.2). They interact with the exposure-guard rerun
(§9.4) and should be settled together with it.

---

## 11. Consolidation leaves the Phase 3-F formal path

### 11.1 What is retired, and what is preserved

**FROZEN.** The **stable/plastic accept–reject mechanism is retired from the revised Phase 3-F
formal campaign.**

**FROZEN.** Its **historical code and reports are not deleted** by this documentation task.
`phase3f_consolidation.py`, the committed smoke records, and the protocol and contract sections
describing the mechanism remain exactly as they are. This amendment removes it from the
**authorized formal path**; it does not erase it from the record.

### 11.2 Why — it answers a different question

**INTERPRETATION.** The stable/plastic mechanism asks:

> Given a stable model and a candidate that has moved, should the candidate **replace** the
> stable one?

That is a model-selection question, and it presupposes that there is something worth
preserving. Phase 3-F must first answer the prior question:

> Is there a useful food-seeking behavior **at all**?

Running an accept–reject audit before the behavior exists spends most of the experiment
deciding which of two models that cannot forage should be kept.

### 11.3 The workload rationale

**INHERITED FACT**, from the committed `workload.json` (`2d2c8d2ee992b068…`), per learned job:

| Category | Episodes per learned job |
|---|---|
| Training | 256 |
| Consolidation | **4,096** |
| Final evaluation | 128 |
| **Total** | **4,480** |

`4096 / 4480 = 0.914285…` — **approximately 91.4%** of the per-job episode count belongs to the
internal consolidation audit rather than to training or to final evaluation. The record's own
note explains the mechanism: 32 consolidation proposals, each measuring **both** the stable
reference and the plastic candidate over 64 episodes.

**INTERPRETATION.** This is a **design-scope problem, not merely a runtime optimization**.
Making consolidation faster would not change the fact that the experiment spends fourteen
episodes auditing for every episode it spends learning, on a question downstream of the one
being asked. The correct response is to remove the mechanism from this phase, not to tune it.

### 11.4 What replaces it

**FROZEN.**

* Active consolidation decisions are replaced by **passive, append-only checkpoints** taken
  after learned episodes **64, 128, 192 and 256**.
* A checkpoint **records development**. It does **not** accept, reject, restore or select
  weights. There is no acceptance criterion, no recovery path invoked on a verdict, and no
  auxiliary evaluation episode generated to feed a decision.
* Checkpoints are append-only: a later checkpoint never overwrites or invalidates an earlier
  one.
* **Autonomous stable/plastic self-selection is deferred** to a later phase, after food-seeking
  behavior has been demonstrated to exist.

**INTERPRETATION.** The Phase 3-E lesson that motivated consolidation — *weight movement is not
evidence of improvement* — is not repudiated. Passive checkpoints honor it differently: instead
of adjudicating each proposed change, they make the developmental trajectory inspectable after
the fact, and no claim of improvement is licensed by the mere existence of a checkpoint.

---

## 12. Evaluation and metrics

### 12.1 Required seed-level reporting

**FROZEN.** The later executable protocol must report, **at seed level**, with per-layout and
per-seed breakdowns accompanying every headline number, and with an interval rather than a
point estimate for every aggregate:

| Metric | Definition |
|---|---|
| Raw `FED` and `STARVED` counts | Integers, not only rates |
| Feeding success rate | `FED / (FED + STARVED)` |
| Time-to-food among successful episodes | Transitions to contact, over `FED` episodes only |
| **Capped** time-to-food | Transitions to contact, **assigning 192 to every `STARVED` episode** |
| Energy at contact | `E_t` at the transition on which contact was detected, before restoration |
| Hunger area under the episode trajectory | The integral of `h_t` over the bout — total deficit endured |
| Collision count and collision rate | Absolute, and per transition |
| Path length | Distance actually travelled |
| Training results in **preregistered chronological blocks** | Blocks fixed before any result is read, so a learning trend is measured against a registered partition |
| Final frozen-policy evaluation on **unseen placements** | Opened once, after every parameter is fixed |
| Condition-level and seed-level **denominators** | Every rate reported with the `n` it was computed over |

**FROZEN.** Experimental units remain **episodes, layouts and independent seeds — never
individual transitions**, as the inherited contract requires.

### 12.2 The causal hunger probe

**FROZEN — the probe's construction constraints:**

* **Hold the binocular belief and the candidate action set fixed.** The probe must not change
  what the agent sees or what it may do.
* **Intervene only on hunger/energy**, and only using values **inside the trained support** —
  an intervention outside the range the agent actually experienced measures extrapolation, not
  causation.
* **Measure whether increased hunger strengthens the relative value, or the selection
  probability, of actions that predict feeding.**
* **Food coordinates may not be used to classify actions** as food-predictive. Classification
  must come from the agent's own value estimates or its own realized outcomes, never from
  privileged geometry.

**DEFERRED / OPEN.** The exact probe construction and its acceptance criterion are **not
defined here** — open-decision item **O8**, whose construction was resolved on 2026-08-22 and whose **acceptance threshold remains open** (§15.3). They must be fixed **before
implementation**, and before any learned-agent outcome metric is inspected.

**INTERPRETATION.** This probe is the only test in §3.3 that addresses the
`energy deficit -> search` arrow directly. Without it, a policy that ignores its own hunger
coordinate entirely and merely became a better wanderer would pass every other test.

### 12.3 Time-to-food alone is not sufficient evidence

**FROZEN.** A **reduction in time-to-food without a maintained or increased success rate is not
evidence of improvement.** The reason is **survivorship bias**: if a policy change makes the
agent succeed only on the episodes where food happened to be close, and starve on the rest, the
mean time-to-food over surviving episodes falls while the organism does worse. This is why
**capped** time-to-food — assigning the full horizon to `STARVED` — is required alongside the
uncapped figure, and why both are reported with their denominators.

---

## 13. Controls carried forward

**FROZEN — recorded, not modified by this amendment:**

| Condition | What it isolates |
|---|---|
| `hunger_two_eye_integrated` | Recurrent two-eye integration — the condition under test |
| `hunger_two_eye_stateless_capacity_matched` | Temporal persistence, and nothing else (capacity-matched instantaneous fusion) |
| `hunger_single_eye_integrated` | One eye; capacity-matched, encoded coverage deliberately not matched |
| `random_walk_baseline` | The existing unchanged policy, on the same worlds, seeds, episodes and horizon |

**FROZEN.**

* **The full-strip perception lineage remains necessary.** Without it each eye encodes 30° of
  its 120° field, bearing 0° falls outside both eyes, and the morphology's binocular overlap
  does not survive into the latent — under which no binocular claim is testable.
* **The capacity-matched stateless correction remains valid.** The 2026-08-17 replacement of the
  zero-parameter fourth condition by `Linear(772,768) -> GELU -> Linear(768,256)` at 790,528
  parameters against the recurrent cell's 791,040 — a 0.065% difference — is carried forward
  intact. It isolates temporal persistence and, as recorded then, it does **not** isolate stereo
  disparity, encoded angular coverage, or parameter count.
* **Condition counts and seeds are not changed by this amendment** — 4 conditions × 4 seeds = 16
  jobs — unless a later workload review explicitly authorizes a change.
* **All conditions must receive paired physical worlds and paired food schedules** wherever
  pairing applies (§10.2, item 3).
* The **unmatched** properties continue to be reported with every reading of the comparison: the
  single-eye control sees 120° of the 180° panorama, and the stateless control has no temporal
  persistence. Neither is argued away.

---

## 14. Claim boundaries

**FROZEN.** The following may **not** be claimed from Phase 3-F alone, under any result:

* **semantic understanding of food** — that the agent knows what food *is*, or represents it as
  a category;
* **consciousness, desire, wanting, or subjective pleasure** — the hedonic pulse is a scalar
  teaching signal with a one-transition lifetime and nothing more;
* **complete autonomy**;
* **stable lifelong self-improvement** — the bout is episodic, and the parameters are the only
  thing that crosses a boundary;
* **continuous homeostasis** — there is no satiety curve, no second meal and no lifetime;
* **biological equivalence** to bacteria, amoebae or leukocytes — §7.1 is inspiration, not a
  model of any organism;
* **stereo superiority**, unless the registered controls isolate it, which the current control
  set does not;
* **general navigation competence** beyond the tested worlds.

**FROZEN — the strongest allowed successful claim.** On success, the strongest statement Phase
3-F licenses is approximately:

> Under an energy-bounded episodic foraging contract, the agent learned a hunger-conditioned
> policy that increased the probability and efficiency of reaching ordinary perceptually
> available food before energy exhaustion, relative to the registered controls and on held-out
> placements.

**FROZEN.** A **null result with a named broken link remains a valid result**, and nothing — not
the learning rate, not the exposure, not the food geometry, not the architecture — is tuned in
response to it inside the same stage. The inherited broken-link chain, restated for the revised
design:

```
natural feeding exposure
-> constant terminal food signal
-> successful-trajectory credit assignment
-> two-eye evidence
-> integrated state
-> useful anticipation
-> hunger-conditioned action
-> environmental consequence
-> correction
-> continued search under energy pressure
```

---

## 15. Explicit open-decision register

### 15.1 Frozen by this amendment

| # | Decision | Section |
|---|---|---|
| F1 | The previous protocol (`swm-p3f-0.2-exploratory`, `db712099…`) and campaign (`692bd5d8…`) remain historically valid but no longer authorize a formal run | §1.2 |
| F2 | New executable protocol, campaign and checkpoint identities are created in the later implementation task, not here | §1.3 |
| F3 | The full-strip perception finding, the frozen encoder weights, the perception pipeline, the lineage and the data namespace are unchanged | §1.4 |
| F4 | The exposure guard must be **rerun** under the revised design; its previous record is never rewritten retroactively | §1.5, §9.4 |
| F5 | Energy, hunger, search, feeding, the hedonic pulse and memory are six distinct terms and are never conflated | §2.1 |
| F6 | "Understanding food" is an operational behavioral claim only | §3.2 |
| F7 | Six minimum tests; accidental contact, and any single test alone, are insufficient | §3.3 |
| F8 | The unit is an **episode** — one foraging bout. "Epoch" is not used | §4.1 |
| F9 | Exactly two terminal outcomes, `FED` and `STARVED`; **no neutral timeout** | §4.2 |
| F10 | Post-feeding satiety and continued life after eating are deferred to a later continuous-homeostasis experiment | §4.3 |
| F11 | Learned parameters persist across episodes; temporary episode memory does not, except through authorized learning updates and passive checkpoints | §4.3 |
| F12 | `E_0 = 0.75`, `h_t = 1 − E_t`, `E_{t+1} = max(0, E_t − 1/256)`, horizon 192, `E_192 = 0` | §5.2 |
| F13 | Metabolic cost is constant and action-independent; moving and turning cost the same; immobility is never made cheap | §5.3 |
| F14 | Hunger does not saturate before the end of the episode | §5.3 |
| F15 | Energy and hunger are internal scalars; no world coordinate or target property may enter the energy/hunger module | §5.3 |
| F16 | The nine-step causal ordering of a transition, including that contact on the final transition counts as `FED`; it must become an executable test | §5.4 |
| F17 | `r_drive = max(0, h_t − h_{t+1})` is replaced; food restores energy to `1.0` and emits one constant pulse `r_food = 1.0` lasting one transition | §6.1, §6.2 |
| F18 | `STARVED` has terminal target `0.0`; ordinary transitions carry no food reward; waiting is never rewarded | §6.2 |
| F19 | With `γ = 0.95`, earlier feeding always has the larger discounted return; a monotonicity guard over contact times 1–192 must be added | §6.2 |
| F20 | Energy restoration, the teaching pulse and the learned weight change are three separate consequences and are never conflated | §6.3 |
| F21 | No chemical field, scent sensor, target vector, distance, bearing, food detector or goal coordinate; food is reachable only through first-person perception and physical contact | §7.2 |
| F22 | The binocular integrator must remain scientifically relevant | §7.2 |
| F23 | With no learned preference, the fallback is non-directional patrol, never immobility | §7.2 |
| F24 | TD(0)-only credit assignment is retired as sufficient | §8.1 |
| F25 | On `FED`, one bounded backward pass over the **lived** trajectory; on `STARVED`, terminal target zero; no invented, future, god's-eye or validation evidence; replay count bounded and recorded | §8.2 |
| F26 | Bootstrap may not force a resolution or move food toward the agent; bootstrap actions carry no learned or privileged direction; trajectories are paired across conditions | §9.3 |
| F27 | Bootstrap runs to a preregistered minimum of natural `FED` events or a hard cap; hitting the cap without the minimum **invalidates** the job; no threshold is ever lowered | §9.3 |
| F28 | Food position varies across episodes, from a deterministic pre-registered manifest; paired seeds get identical schedules; condition identity and learned metrics never influence placement | §10.2 |
| F29 | Roles stay disjoint; food is reachable; placement never follows FOV, aperture, policy or predicted path; evaluation placements are unseen during training | §10.2 |
| F30 | The stable/plastic accept–reject mechanism leaves the formal path; its historical code and reports are **not** deleted | §11.1 |
| F31 | Passive, append-only checkpoints after learned episodes 64, 128, 192 and 256; they record, they never select | §11.4 |
| F32 | Autonomous stable/plastic self-selection is deferred until food-seeking behavior is demonstrated | §11.4 |
| F33 | The seed-level metric set of §12.1, with denominators, intervals and preregistered chronological blocks | §12.1 |
| F34 | A causal hunger probe is required, with belief and action set held fixed, intervening only within the trained support, never classifying actions by food coordinates | §12.2 |
| F35 | Reduced time-to-food without a maintained success rate is not evidence (survivorship bias) | §12.3 |
| F36 | The four registered conditions, the full-strip lineage and the capacity-matched stateless correction are carried forward unmodified | §13 |
| F37 | The prohibited-claim list, and the single strongest allowed successful claim | §14 |

### 15.2 Resolved 2026-08-22 by the minimal implementation

Nine of the eleven open decisions were resolved under explicit authorization by the
implementation task of 2026-08-22, and are recorded here rather than left to be recovered from
code. The executable form of each is
[`V0_2_PHASE_3F_ENERGY_FORAGING_PROTOCOL.md`](V0_2_PHASE_3F_ENERGY_FORAGING_PROTOCOL.md)
(`swm-p3f-0.3-energy-foraging-exploratory`).

| # | Resolution | Where |
|---|---|---|
| O1 | **Minimal search, not a run-and-tumble controller.** A registered locomotor action is attempted on every non-terminal transition; there is no idle or no-op action and none may be added. A collision may realize zero displacement but still consumes the transition and its energy. Before learned values exist, and on a numerically tied or non-finite candidate value, the agent falls back to the registered non-directional patrol — never to immobility. Learned phase keeps `ε = 0.20`; the selector scores the existing 15 candidates through the forward path, the belief and `V_food(b_t, h_t)`. Hunger is supplied to the value system and **no desperation curve is hard-coded**. One bodily weakness rule: `translation_scale(E) = clip(E/E_0, 0, 1)`, applied to translation only — rotation, rendering, latents, integration, capacity and learning rate are untouched. Candidate prediction uses the **effective** action; nominal and effective are recorded separately. | protocol §3 |
| O2 | **Full-episode Monte Carlo.** One bounded backward pass over the lived bout, after the terminal event. Zero-based indexing: `G_t = γ^(T-1-t)·R_FOOD` on `FED` (so the contacting transition receives exactly `R_FOOD`), `G_t = 0` on `STARVED`. The registered value optimizer and learning rate are unchanged — only the target changed. No multi-pass replay, no external consolidation dataset. | protocol §4 |
| O3 | Bootstrap **minimum natural `FED` events = 16**. | protocol §5 |
| O4 | Bootstrap **hard cap = 128 episodes**; reaching it without the minimum marks the job `INVALID`, never "failed learning", and neither number may be adjusted in response. | protocol §5 |
| O5 | **New data namespace `swm-p3f-0.3-energy-foraging-exploratory`**, distinct from the superseded `swm-p3f-0.1-exploratory`. Placement key = `(data_namespace, role, world_seed, layout_id, episode)`; condition, model seed, weights, learned metrics, FOV state, candidate action and policy output are all excluded, and a forbidden component **raises** rather than producing a different number. The perceptual-lineage namespace stays frozen at the historical value, so `lineage_id` is byte-identical and Step Zero is not re-run. | protocol §1.2, §6.1 |
| O6 | **Existing geometry and legality rules reused verbatim** — one non-collidable 12-gon, radius 1.8, existing band and clearance. Added minimums only: no food–body overlap and no initial contact at `t = 0`, legal free space, deterministic bounded resampling with the count recorded, and a 32-bearing reachability check that **stops the pipeline** rather than resampling into something friendlier. No visibility or FOV criterion exists, and its absence is checked by test. | protocol §6.2 |
| O9 | Bootstrap runs **before** the learned phase and consumes none of it; **exactly 256 learned episodes** follow; passive checkpoints at learned episodes **64/128/192/256**; final evaluation **128** episodes. | protocol §7 |
| O10 | **`epsilon_external = 0.0`** at evaluation, weights frozen, zero parameter updates. The patrol fallback may still fire on a tie or non-finite value, drawing from a manifest-fixed evaluation stream, and its invocation rate is reported — a policy depending almost entirely on fallback has not demonstrated learned foraging. | protocol §8 |
| O11 | Workload regenerated from executable configuration, reporting bootstrap maximum and expectation, 256 learned, 128 evaluation, `FED`/`STARVED` Monte Carlo updates, forward-model updates, encoder calls by condition, candidate evaluations, checkpoint operations, and the smoke, probe and full-campaign shapes. **Consolidation is an explicit zero.** The record states in its own body that it authorizes nothing. | protocol §11 |

### 15.3 Still open — requires Pato's approval

**Neither of the following may be selected silently.** Claude Code may analyze them and present
bounded alternatives with trade-offs; it may not choose. While they are open,
`authorize_formal` raises for every input before it examines a token, and no token is minted.

| # | Open decision | Why it is open | Section |
|---|---|---|---|
| O7 | Formal success thresholds for every test in §3.3 | Must be preregistered before any learned-agent outcome metric is inspected | §3.3, §12 |
| O8 | The causal hunger-probe **acceptance threshold**. Its *construction* was resolved on 2026-08-22 and implemented as an `EXPLORATORY_DIAGNOSTIC_ONLY` artifact that returns `verdict: null`; the threshold that would turn it into a claim is untouched | The probe defines what "hunger causes search" means operationally, and a threshold chosen after seeing a result would define it to be true | §12.2, protocol §9 |

---

## 16. What this amendment does not do

* It starts **no** implementation. No module, configuration, manifest, dataset, test, notebook
  or experiment directory is created or modified by it.
* It authorizes **no** run — not the exposure-guard rerun, not a smoke, not training, not
  evaluation, not a formal campaign.
* It opens **no** sealed split and reopens **no** closed phase. Phase 3-D and Phase 3-E are
  untouched.
* It changes **no** frozen, closing or result document, and **no** committed scientific
  artifact.
* It deletes **no** historical code, record or reasoning. The hunger-reward design and the
  stable/plastic mechanism remain in the repository as the record of what was designed and why.

The next step after this amendment is a separate, explicitly authorized implementation plan
that resolves the two decisions still open in §15.3. The executable identities of §1.3 were created on 2026-08-22 as
`swm-p3f-0.3-energy-foraging-exploratory` — see
[`V0_2_PHASE_3F_ENERGY_FORAGING_PROTOCOL.md`](V0_2_PHASE_3F_ENERGY_FORAGING_PROTOCOL.md).
