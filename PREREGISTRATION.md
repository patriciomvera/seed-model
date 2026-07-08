# Seed World Model v0.1 — Pre-Registration

**Version:** 0.1-draft
**Status:** NOT YET FROZEN. This document becomes binding at the git commit that
removes every `[SPECIFY BEFORE FREEZE]` marker below. No experimental run, and no
inspection of any stratified result, may precede that commit.
**Predecessor:** Lexical Consensus. v0.1 inherits the **frozen encoder weights**
(the perceptual geometry), with no gradients ever flowing into it. It does **not**
inherit the Lexical Consensus concept tiers: those require tiered visual content that
is **not present** in v0.1's distance-only input. The concept tiers enter only in
**v0.2** (see §1.5).

---

## 0. Standing commitment (read first)

This document exists to protect against one specific, well-documented failure: that
once data is seen, the mind — any mind — finds a way to read almost any result as
compatible with what it hoped for. The defense is to commit, in advance, to what each
outcome will mean.

**What is falsifiable here is the *hypothesis*, not the *line of research*.**
A falsified hypothesis is a positive result that reorients the program. It is never a
reason the work "failed," and it is never grounds to abandon the inquiry. The decision
table in §9 contains no row that reads "abandon." Every row continues the program;
only the *status of a hypothesis* changes.

---

## 1. Background

Lexical Consensus established that, under a frozen perceptual geometry, label
acquisition follows a perceptual-coherence gradient — native categories easiest,
coherent overextensions still highly learnable, arbitrary far-disjunctive concepts
degrading toward chance — and that this gradient is governed by the geometry of the
perceptual substrate, not by semantic relatedness, and not by the metric used to
define the tiers. It also showed that frozen geometry both enables acquisition and
imposes a boundary on what can be acquired without representational adaptation.

Seed World Model asks the adjacent question on the time axis: **is what can be
*predicted* bounded by the same geometry that bounds what can be *named*?**

---

## 1.5 Program structure: two milestones, one frozen geometry

An external review caught a scoping imprecision in an earlier draft: it framed the
Lexical Consensus concept tiers (native / coherent-overextension / far-disjunctive) as
the independent variable for v0.1. But the v0.1 world the code implements gives the
agent **only first-person distance profiles** from raycasting in a closed 2D world — no
visual identity, no image content, no CIFAR-like material. The LC tiers are therefore
**not present in the v0.1 input**, and no lexical-tier transfer can be measured there.
The program is split accordingly.

**"Same frozen geometry" means same encoder *weights*, not same input *manifold*.**
Both milestones read the world through the *identical* frozen encoder inherited from
Lexical Consensus (no gradients ever flow into it). What differs is *what is fed to it*:
v0.1 feeds distance-derived first-person views of an identity-free world; v0.2 feeds
tiered visual content. Holding the weights fixed while changing the input is precisely
what separates a property of the *geometry* from a property of the *stimulus set*.

**v0.1 — distance-only geometric substrate (current; complete in itself).** The agent
observes only first-person distance profiles; object/wall identity is never given (walls
and objects are indistinguishable except by the geometry of the distance profile — see
SCHEMA.md §4). **No Lexical Consensus tier claim is made in this milestone.** The
construct measured is **local latent continuity under ego-motion**: the sensitivity of
the frozen encoder to smooth interiors, nearby surfaces, and object/background or
occlusion borders. The candidate geometric hypothesis stratifies predictive difficulty
as **interior / smooth < near-surface < border / occlusion discontinuity**. This
milestone stands on its own and can be published independently. Its framing question:
*Can prediction begin before objects have names?*

**v0.2 — LC-tiered visual-content transfer (future; committed direction, NOT required
to close v0.1).** The Lexical Consensus tier-transfer hypothesis is tested only in a
future condition where scene content contains visual material organized by the same
registered LC tiers (native / coherent-overextension / far-disjunctive). **Only there**
are the LC tiers treated as the inherited independent variable. This requires building
tiered visual content into the world (textures/images and their frozen-latent encodings)
— real work deferred to v0.2. Nothing in v0.1 depends on it. (In the renumbered roadmap,
world dynamics becomes v0.3 and the second agent v0.4.)

---

## 2. Scope

**In scope (v0.1).** A single agent with the inherited frozen perceptual geometry, in
a static 2D world, whose action is to move its viewpoint, learning to predict the next
latent percept conditioned on its action (one-step), with ego-motion subtracted
(corollary discharge). The dependent variable is the structure of its prediction error.
The agent's observation is a first-person **distance profile** (raycasting); object and
wall identity are not provided, so the Lexical Consensus concept tiers are **not
present** in the v0.1 input (§1.5).

**Explicitly out of scope — not claimed, not tested in v0.1:**
- A *full* world model. In a static world, LeCun's first criterion (predict the
  evolution of the system) is trivial, and his second (predict under control of action
  and its effect on the environment) is only partial — the action moves the viewpoint,
  not the world. v0.1 is an action-conditioned forward model of observation over a
  static scene: the base case, stated honestly.
- Anything social. No second agent, no peer recognition, no communication.
- Conceptualization or "understanding." We test whether the agent **detects** geometric
  structure in its error, not whether it forms concepts.
- Planning or action-on-environment.
- Any lexical-tier claim. The native / coherent-overextension / far-disjunctive tiers
  are absent from v0.1's distance-only input; testing their transfer is v0.2 (§1.5).

---

## 3. Hypotheses

**H1 (primary, v0.1) — geometric-continuity gradient.** One-step predictive accuracy in
the frozen latent space is bounded by the **local continuity of the perceptual manifold
under ego-motion**. *Registered prediction:* monotonic ordinal prediction error,
**interior / smooth < near-surface < border / occlusion discontinuity**. This is the
v0.1 form of "geometry bounds prediction"; it makes no reference to lexical tiers, which
are absent from the input.

**H1-border (registered sub-prediction, v0.1).** At object/background transitions and
occlusion edges — where an object edge sweeps into or out of the field of view,
producing a real step in the distance profile — prediction error is elevated relative to
smooth interiors. This is the hardest stratum of the continuity gradient and its most
diagnostic test.

**H1-dissociation (v0.2, deferred).** Where perceptual distance and semantic relatedness
disagree, prediction error tracks **perceptual** distance, not semantic relatedness.
This requires tiered visual content carrying semantic identity and is therefore a
**v0.2** hypothesis (§1.5); it is not testable on v0.1's identity-free distance input.

**H0 (v0.1).** One-step prediction error is independent of the geometric-continuity
stratum (flat across interior / near-surface / border), or tracks a non-geometric
variable (e.g. frequency) that survives the geometry controls in §6.

---

## 4. Variables

- **Independent variable (v0.1):** geometric-continuity stratum — **interior / smooth**,
  **near-surface**, **border / occlusion discontinuity** — derived from the geometry of
  the first-person distance profile, not from lexical tiers. (The LC tiers native /
  coherent-overextension / far-disjunctive are the **v0.2** independent variable,
  inherited verbatim there; §1.5.)
- **Dependent variable:** one-step prediction error in the frozen latent space.
  - Primary metric: latent cosine distance between predicted and actual next latent.
  - Secondary metric: latent MSE. `[SPECIFY BEFORE FREEZE: confirm primary/secondary]`
- **Primary *skill* metric:** the **Predictive Skill Score** (`PSS = 1 − E_model/E_copy`),
  built on the distance above against the copy-last baseline (C2). The latent distance
  here is what feeds `E_model` and `E_copy`; PSS is the normalized skill read from it.
  Full definition, gates, and freeze checklist in **§6.5**. (This subsumes the earlier
  "Ego-motion Subtraction Index" / "Action Dependence Index" vocabulary — those are
  *readings within the PSS family*, not separate metrics; §6.5.3, §6.5.5.)
- **Stratification:** by continuity stratum / region (interior vs near-surface vs
  border-occlusion).

---

## 5. The five fields

| Field | H1 (v0.1 — geometric continuity) | H1-dissociation (v0.2) | H1-border (v0.1) |
|---|---|---|---|
| **Construct** | Predictability of a percept as a function of its local continuity in the frozen geometry. | Whether the predictability boundary is *perceptual* or *semantic*. | Whether the predicting-boundary coincides with or diverges from the naming-boundary. |
| **Proxy** | One-step latent prediction error, stratified by continuity stratum (interior / near-surface / border). | Prediction error on tiered stimuli where perceptual and semantic distance are deliberately decorrelated. | Prediction error at object-interior vs object-border regions. |
| **Expected direction** | Error rises monotonically interior → near-surface → border. | Error follows perceptual distance; semantic distance adds no predictive power once perceptual distance is controlled. | Border error > interior error where surfaces cross discontinuously under motion. |
| **Falsification criterion** | Error flat across strata after adequate training, surviving the shuffled-geometry control. | Error tracks semantic relatedness rather than perceptual distance. | No interior/border gap, or the gap is uncorrelated with manifold continuity. |
| **Proxy limitation** | Latent error conflates encoder fidelity with dynamics learnability — disentangled by C1. | Requires v0.2 tiered content; not measurable on v0.1's identity-free input. | Border jumps may reflect the trivial outer-boundary geometry rather than interior-object discontinuity — gated by the C5 walls-only baseline. |

---

## 6. Controls and baselines (mandatory; committed with the code, not added post hoc)

- **C1 — Shuffled geometry.** Re-run with the frozen perceptual geometry shuffled. The
  stratum effect (continuity gradient) **must vanish**. If it survives, the effect is an
  artifact of the setup, not of the geometry, and H1's geometric interpretation is
  invalidated *regardless* of how clean the raw gradient looks. **"Shuffled" is
  neighborhood-destroying, not a coordinate renaming:** the control must break the
  observation↔embedding correspondence (assign each state's embedding to the *wrong* state
  / destroy the local neighborhood) while preserving the *marginal* embedding statistics.
  A distance-preserving transform — permuting embedding dimensions, a fixed rotation, any
  orthogonal map — leaves cosine/L2 distances unchanged and makes the control **vacuous**;
  it is explicitly excluded. (Operationalized in §6.5.5.)
- **C2 — Dumb baseline.** A copy-last-latent predictor. The model must beat it by a
  pre-set margin `[SPECIFY BEFORE FREEZE]`; otherwise we are measuring a static scene
  holding still, not prediction.
- **C3 — Sought null.** The regime where geometry caps predictability no matter how long
  we train — the mirror of Lexical Consensus's boundary on what is acquirable without
  representational adaptation. Locating this floor is a registered objective, not a
  disappointment.
- **C4 — Matched-motion evaluation (v0.1).** Compare skill across **matched action
  magnitudes** and **matched starting-distance bands**, so "predictable" cannot stand in
  for *easier / smaller movement* rather than geometry. *(In v0.2, where tiered visual
  content exists, this becomes the original **homogeneous-pool** evaluation — pools matched
  for frequency and related confounds; §1.5. That pool framing is LC-derived and not
  measurable on v0.1's distance-only input.)*
- **C5 — Walls-only gate (v0.1).** Before crediting any interior-object skill, measure skill
  in the *same closed world with no interior objects*: how much comes from the trivial
  geometry of the outer boundaries alone. Interior-object skill is the margin over this
  walls-only baseline. *(In v0.2, where foreground/background identity exists, this becomes
  the original **background-representation** gate — verifying that "background / empty"
  occupies a stable, coherent region of the latent space so border jumps are not encoder
  artifacts; §1.5. Foreground/background has no clear meaning in v0.1's distance-only
  percept.)*
- **C6 — Action-shuffle.** Randomly permute the action labels while keeping the latent
  transition sequence intact, and re-evaluate. If performance does **not** degrade, the
  model is not using action-conditioning — it has learned an unconditioned sequence
  predictor, and v0.1 has failed as a *forward-model* test (the whole claim is
  `current latent + action → next latent`). Cheap, decisive, and directly tied to what
  v0.1 asserts.

---

## 6.5 Predictive Skill Score (PSS) — the primary skill metric

This section formalizes the measurement already implied by the controls in §6. It adds
**no new claim and moves no threshold**; every numerical value is `[SPECIFY BEFORE
FREEZE]`. PSS is the primary *skill* metric (§4); the gates in §6.5.5 are readings of the
§6 controls, reported and passed **separately** — PSS says *how much* skill there is, the
gates say *what kind*. They are deliberately **not collapsed into one scalar**.

### 6.5.1 What PSS measures

Let `o_t` be the observation at step `t` (a rendered view of the static world), `φ` the
frozen DINOv2 encoder (`φ(o_t)` the perceptual embedding), `a_t` the action (viewpoint
change only, in v0.1), and `f_θ` the learned action-conditioned forward model. The model
produces a one-step prediction in the frozen embedding space:

```
φ̂(o_{t+1}) = f_θ( φ(o_t), a_t )
```

The per-step error is the latent distance between the predicted and the true next
embedding:

```
e_t = d( f_θ(φ(o_t), a_t),  φ(o_{t+1}) )
```

`E_model` = mean of `e_t` over the **held-out layouts** (layout-level split per §7 — *not*
held-out steps within seen layouts). `d` is the latent distance already registered in §4.

The error is measured **against the agent's own sampled embeddings, never against "the
world as it is."** This is the *Umwelt* scoping (von Uexküll; FRAMING.md): the frozen
DINOv2 geometry is the only world the agent has access to. See §6.5.7.

### 6.5.2 Distance choice `d` (single source of truth: §4)

`d` is the latent distance registered in §4 — primary **latent cosine distance**, secondary
**latent MSE**, left as `[SPECIFY BEFORE FREEZE: confirm primary/secondary]`. PSS inherits
that same `d`. The training loss and the evaluation `d` need not coincide, but `d` must be
**fixed before any held-out result is seen**. Cosine is recommended (scale-invariant,
robust to embedding-norm drift, and matches how DINOv2 geometry is conventionally read);
L2/MSE is the natural training loss and may be reported alongside.

```
d := [SPECIFY BEFORE FREEZE: cosine | L2]     # = §4's primary metric; do not re-specify here
```

### 6.5.3 Primary metric — the Predictive Skill Score

Against the **persistence / copy-last baseline** (this is control **C2**),
`f_copy = φ(o_t)` — "predict no change":

```
E_copy = mean_t  d( φ(o_t),  φ(o_{t+1}) )

PSS = 1 − E_model / E_copy          # range (−∞, 1]
```

| PSS | meaning |
|---|---|
| `= 1` | perfect one-step prediction |
| `> 0` | model beats persistence — it predicts change better than "nothing changes" |
| `= 0` | no better than copy-last — the degenerate trap |
| `< 0` | worse than doing nothing |

PSS **normalizes for how much the world actually changes per step** (how much viewpoint
motion there is), exactly as a meteorological skill-score normalizes for the
autocorrelation of the weather. This makes it comparable across layouts that differ in
step-to-step change.

A positive PSS is **necessary but not sufficient** to claim learned structure: beating
persistence can still ride on memorization, on non-geometric cues, or on trivial geometry.
That is what the control-readings in §6.5.5 rule out.

**Vocabulary reconciliation (correction to earlier framing).** PSS is *the* primary metric.
The "**Ego-motion Subtraction Index**" and "**Action Dependence Index**" named in earlier
framing are **not separate metrics** — both are readings within the PSS family. The Action
Dependence Index is **ADI** (§6.5.5). The Ego-motion Subtraction Index is **PSS itself**
read in the ego-motion-subtracted forward model — the margin by which prediction beats
copy-last once ego-motion is accounted for — not an independent quantity.

### 6.5.4 The `E_copy` floor (numerical stability — mandatory)

`PSS = 1 − E_model/E_copy` is unstable as `E_copy → 0`. In a static world sampled with
**small viewpoint motions**, copy-last is near-perfect, so `E_copy → 0` and PSS
explodes / becomes absurd (a division by a vanishing denominator, not a signal). A
pre-registered floor guards this:

> **PSS is reported only for evaluation regimes where `E_copy > ε_motion`**
> `[SPECIFY BEFORE FREEZE]`.

Regimes below the floor carry no interpretable skill signal — the world barely changed, so
there is nothing for prediction to beat. They are **recorded as excluded, never silently
dropped** (per the §8 discipline).

### 6.5.5 Control-readings (the gates)

Each control in §6 becomes a quantitative PSS reading. Thresholds `[SPECIFY BEFORE
FREEZE]`; signs and directions are fixed here. Reported and passed **separately** (§8),
never summed into PSS.

**Skill (C2).** `PSS > [SPECIFY]` on held-out layouts. The model predicts change better
than persistence.

**Geometry-dependence (C1) — the core falsification.** Under shuffled geometry, skill must
collapse:

```
PSS_shuffled-geom ≤ [SPECIFY, ≈ 0]     and     drop = PSS − PSS_shuffled-geom > [SPECIFY]
```

*The v0.1 claim (pure geometric).* The **frozen perceptual geometry is the binding
constraint that makes prediction possible**. If shuffling it does **not** hurt prediction,
then the geometry was not what carried prediction, and H1's geometric interpretation fails
— *regardless of how clean the raw gradient looks*. Stated positively: when skill collapses
under the shuffle, **DINOv2's structure — not some other signal — is what carries
prediction**. This reading makes **no reference to lexical tiers or "two boundaries"**; the
cross-faculty (naming-vs-predicting) synthesis is a v0.2 question (§1.5).

*Definition of "shuffled geometry" — mandatory (this is the full operational form of C1).*
The control **must destroy neighborhood structure, not merely rename coordinates.** A
coordinate renaming — permuting embedding *dimensions*, applying a fixed rotation, or any
distance-preserving orthogonal transform — leaves cosine (and L2) distances unchanged, so
PSS would **not** collapse and the gate would be **vacuous**. The control must instead
**break the observation↔embedding correspondence while preserving the marginal embedding
statistics**: e.g. assign each state's embedding to the *wrong* state, or otherwise destroy
the *local neighborhood* structure while keeping the *global* embedding distribution
intact. Restated for the record: **the control must destroy neighborhood structure, not
merely rename coordinates.** (Without this, the gate is mathematically ill-specified.)

**Action-dependence (C6) → ADI.** With action labels permuted while the latent transition
sequence is held intact (exactly control C6):

```
PSS_action-shuffle = 1 − E_action-shuffle / E_copy

ADI = PSS − PSS_action-shuffle          # the action-dependence reading, as a clean scalar
```

*Interpretation.* `PSS > 0` with **low ADI** = the model predicts *continuity* (it rides
the persistence structure, not its own action). `PSS > 0` with **high ADI** = the model
**genuinely uses its own action**. Gate: `ADI > [SPECIFY]` (equivalently
`PSS_action-shuffle ≤ [SPECIFY]`). This is the PSS-terms reformulation of the earlier
"Action Dependence Index" (§6.5.3) and the quantitative form of the §8 action-conditioning
gate.

**Trivial-geometry / walls-only (C5 — v0.1 reframe).** In a **distance-only** percept,
"foreground/background" has no clear meaning, so the background-representation reading is
replaced by a **walls-only** condition: the *same closed world with no interior objects*.

```
PSS_walls-only = [SPECIFY ceiling]          # skill from the trivial outer-boundary geometry alone
interior-object skill = PSS − PSS_walls-only
```

This measures how much skill comes from the trivial geometry of the outer boundaries
alone, so it cannot masquerade as skill about interior objects. *(The original
background-only reading — removing a foreground/agent-relevant signal — requires
foreground/background identity and is a **v0.2** reading; §1.5. It is not measurable on
v0.1's distance-only percept.)*

**Matched-motion / matched-local-change (C4 — v0.1 reframe).** The "homogeneous-pool"
reading comes from LC concept-pools/tiers and does not apply to v0.1. It is replaced by a
**matched-motion** gate: compare PSS across **matched action magnitudes** and **matched
starting-distance bands**, so skill cannot be explained merely by *easier / smaller
movement* rather than geometry.

```
PSS stable across matched-motion strata within [SPECIFY]
```

*(The original homogeneous-pool reading comes from LC concept pools and is a **v0.2**
reading; §1.5.)*

**Layout-generalization (§7 split / §8 gate).** Skill on held-out layouts must not be an
artifact of memorizing seen layouts: `PSS_heldout-layouts > [SPECIFY]` and the gap to
training-layout skill stays below `[SPECIFY]`. The layout-level split (§7) exists to catch
memorization masquerading as learning; PSS makes the gate quantitative.

**Sought null regime `N` (C3) — a committed prediction, not a fallback.** There is a regime
where the design predicts **no skill** (the geometry floor of C3). Finding
`PSS > [SPECIFY]` there is a **falsification, not a bonus**. State the regime and threshold
before freeze. (*Odysseus at the mast*: the null is a committed prediction, not something
reached for after the fact.)

### 6.5.6 PSS stratified by the H1 geometric regime (wires PSS to H1)

Beyond the global scalar and the matched-motion gate, PSS is reported **stratified by the
H1 continuity gradient** — interior / smooth, near-surface, border / occlusion
discontinuity (§3, §4). The strong question is not "*is PSS > 0?*" but "*does the pattern of
PSS across regimes follow the interior < near-surface < border gradient H1 predicts?*"

Because H1 registers error rising interior → near-surface → border, **stratum-PSS should
fall** in the same order: skill highest in smooth interiors, lowest at borders. A model
with positive *mean* PSS could still predict well in smooth interiors and poorly at
borders:

- a **monotone decline** in stratum-PSS (high interior → low border) **confirms H1-border**
  — borders are where prediction breaks, as predicted;
- **flat** stratum-PSS (uniform skill, no geometric gradient) **refutes** it.

This stratified pattern — **not** the scalar — is what makes PSS a test of the *specific*
geometric hypothesis in §3, rather than just a skill number. It is analyzed by the §7
ordinal-trend machinery (Jonckheere–Terpstra for the ordered alternative; mixed-effects
with stratum as fixed effect, seed as random effect), now applied to stratum-PSS as well as
to raw stratified error, and it must survive the C1 shuffle (§6.5.5) to carry a geometric
interpretation.

### 6.5.7 What PSS does *not* measure

PSS quantifies how well `f_θ` fits the **projected / sampled space** — the frozen DINOv2
geometry through which the agent observes the world. It does **not** measure correspondence
to the world-as-it-is. Only the **margin over the controls** (C1 geometry, C6 action, C5
walls-only) licenses language like "learned spatial structure" or "perception"; raw PSS
alone licenses only "fits its own sampled stream." Keep the claim scoped to the projected
space, as with the DINOv2 data-scale caveat (FRAMING.md).

**Scope vs active inference (do not overreach).** PSS is a **modest operational metric**:
*does the model beat copy-last, and does that beating depend on its own action?* It is
**compatible with, but is not evidence for**, the strong normative claims of active
inference / the free-energy principle (that behavior minimizes variational free energy).
PSS measures predictive skill and its action-dependence; it does **not** measure
free-energy minimization, and **no PSS result should be read as confirming active
inference**. Predictive-processing / active-inference framing appears as *inspiration only*
in PROTOCOL.md; this is the same discipline as the "what PSS does not measure" scoping
above and the over-attribution caveat in FRAMING.md.

### 6.5.8 Thresholds to freeze (checklist)

- [ ] `d` (cosine | L2) — confirm §4 primary/secondary
- [ ] `E_copy` floor `ε_motion` (§6.5.4)
- [ ] Skill (C2): PSS minimum
- [ ] Geometry (C1): `PSS_shuffled-geom` ceiling **and** minimum drop; **and** the committed
      neighborhood-destroying shuffle construction (§6.5.5)
- [ ] Action (C6): ADI minimum / `PSS_action-shuffle` ceiling
- [ ] Walls-only (C5): `PSS_walls-only` ceiling / interior-object margin
- [ ] Matched-motion (C4): cross-stratum stability band
- [ ] Layout-generalization (§7): held-out minimum and max train/heldout gap
- [ ] Sought null (C3): null-regime ceiling + regime definition
- [ ] Stratified H1 gradient (§6.5.6): registered ordinal direction + minimum effect size

---

## 7. Analysis plan

- **Replication / variance.** `[SPECIFY BEFORE FREEZE: N ≥ ___ seeds]`. Report
  distributions, not point estimates.
- **Primary test (H1).** Ordinal trend across the three tiers (e.g. Jonckheere–Terpstra
  for the ordered alternative), plus a mixed-effects model with tier as a fixed effect
  and seed as a random effect. Significance level and minimum effect size fixed here:
  `[SPECIFY BEFORE FREEZE]`.
- **Dissociation (H1-dissociation).** On the decorrelated set, test whether semantic
  distance retains predictive power over error after perceptual distance is partialled
  out. Registered direction: it does not.
- **Border (H1-border).** Paired interior-vs-border comparison on matched categories,
  conditional on the C5 gate passing.
- **Generalization, not memorization.** All reported prediction error is on **held-out
  configurations**. The train/test split is made at the **scene-layout level**, not only
  at the transition level: no exact state–action–next-state transition observed during
  training may appear in the test set, and held-out layouts are scenes never trained on.
  Training error is never the reported metric: a static finite world is memorizable, and
  a memorized map yields zero training residual with no predictive structure. The split
  is fixed and committed before training.
  - **Held-out axis (v0.1) — committed: layout-level only.** The v0.1 held-out axis is
    **scene layout**. A reserved set of whole scene layouts (object arrangements) is never
    seen in training and is used only for evaluation, testing generalization to unseen
    arrangements. This axis is a **decided design commitment**, no longer open — it is not
    a `[SPECIFY BEFORE FREEZE]` choice. What remains open are only the split's **numeric
    parameters**: the train/held-out layout proportions and the maximum train-vs-held-out
    skill gap (the layout-generalization gate, §6.5.5) are `[SPECIFY BEFORE FREEZE]`, since
    those need data.
  - **Deferred axes (explicitly not held out in v0.1).** *Held-out object shapes* (e.g.
    train on squares, evaluate on triangles) are **deferred**: v0.1 has only two simple
    geometric shapes, so an object-level split would be too small and noisy to support a
    claim. It is a future refinement, once the world carries a richer object set. *Held-out
    concept pairs* are **v0.2 vocabulary**: they presuppose lexical tiers / nameable content
    that v0.1's distance-only input does not have (§1.5), and are deferred to v0.2
    accordingly. Neither is a live v0.1 held-out axis.
- **"Adequate training" — defined operationally to prevent under-training masquerading as
  a geometry floor:** training continues until validation error plateaus under criterion
  `[SPECIFY BEFORE FREEZE: e.g. < X% improvement over Y steps]`.

---

## 8. Outcome-neutral quality gates

A run is admissible — *before its stratum results are examined* — only if all hold:
1. The frozen geometry received no gradients (verified, logged).
2. The model beats the C2 dumb baseline by the pre-set margin.
3. The model degrades under the C6 action-shuffle (i.e. it is genuinely
   action-conditioned).
4. The C5 walls-only check passes (interior-object skill exceeds the walls-only baseline).
5. Training reached the defined plateau, and all reported error is on the committed
   held-out split.

A run failing any gate is fixed and re-run; its tier results are not interpreted.

---

## 9. Decision table — every outcome is planned

| Observed outcome | Interpretation | Action (none is "abandon the line") |
|---|---|---|
| Monotonic gradient across strata; vanishes under C1 shuffle | H1 supported — predictive difficulty tracks manifold continuity | Report as primary v0.1 result |
| Gradient holds, and (in v0.2) error tracks perceptual not semantic distance | Strong H1 — one geometric substrate, two faculties | Headline finding (spans v0.1 → v0.2) |
| Partial gradient **with** interior/border dissociations | Two *related but distinct* boundaries (separability vs continuity) | Reframe paper around the dissociation — the most-expected outcome |
| Flat across strata, after adequate training, surviving C1 | **H1 falsified** — continuity does **not** bound prediction here | Positive finding; report it; next version asks *why* |
| Error floors at *all* strata (v0.1's distance-only substrate too impoverished to express the continuity gradient) | v0.1 underpowered to express the gradient | Methodological contribution stands; carry the test to richer input in v0.2 (tiered visual content) |
| Stratum effect **survives** C1 shuffle | Artifact, not geometry | Geometric claim withheld; debug pipeline before any interpretation |

Note that the third and fourth rows — the ones an unguarded mind would most want to
soften into "the effect is just subtle" or "it'll show up later" — are exactly the ones
this table fixes in advance, so they cannot be softened after the fact.

---

## 10. What is NOT pre-registered

Any analysis not specified above is **exploratory** and will be labeled as such in the
paper. Explicitly flagged as exploratory if they arise: anything concerning a second
agent, environment dynamics, lexical-tier transfer (v0.2), or concept formation.
Exploratory findings may motivate the next pre-registration; they do not count as
confirmation of H1.

---

## 11. Amendments (append-only)

Any change after the freeze commit — and any substantive pre-freeze revision — is
recorded here with date and rationale. The frozen text above is never edited; amendments
only add.

| Date | Change | Rationale |
|---|---|---|
| 2026-07-03 | Scoped v0.1 to a **distance-only geometric-continuity** hypothesis; moved the Lexical Consensus **tier-transfer** hypothesis (and H1-dissociation) to a future **v0.2** milestone with tiered visual content; renumbered the roadmap (world dynamics → v0.3, second agent → v0.4); clarified that "same frozen geometry" = same **encoder weights**, not same **input manifold**. | External review caught that v0.1's implemented input contains **no LC-tiered content** — the agent observes only distance profiles — so a lexical-tier transfer gradient is not measurable in v0.1. Pre-freeze scoping/framing correction. |
| 2026-07-08 | **Froze the v0.1 held-out axis to layout-level.** Resolved the §7 held-out-axis marker (`[SPECIFY BEFORE FREEZE: which axes are held out — layouts, objects, concept pairs]`) into a committed decision: the v0.1 held-out axis is **scene layout only** (reserved whole layouts, unseen in training, evaluated for generalization to unseen arrangements). **Objects** (held-out object shapes, e.g. train-on-squares / evaluate-on-triangles) and **concept pairs** are explicitly recorded as **deferred, not live v0.1 axes** — objects deferred because v0.1 has only two simple geometric shapes (an object-level split would be too small/noisy to support a claim; awaits a richer object set), concept pairs deferred to **v0.2** because they presuppose lexical tiers / nameable content absent from v0.1's distance-only input (§1.5). This freezes only *which axis* is held out (a design decision); the split's **numeric parameters** (train/held-out proportions, max train-vs-held-out skill gap in the layout-generalization gate, §6.5.5) remain `[SPECIFY BEFORE FREEZE]` pending data. | Removes the last v0.2 vocabulary residue (concept pairs) and a premature object-level axis from the v0.1 split spec before freeze; aligns §7 with the layout-level language already used in §6.5.1, §6.5.5, §6.5.8, and §8. Pre-freeze scoping fix; no numeric threshold set. |
| 2026-07-07 | Integrated the **Predictive Skill Score** (`PSS = 1 − E_model/E_copy`) as the primary *skill* metric (new **§6.5**; pointer added in §4), reconciling the earlier "Ego-motion Subtraction Index" / "Action Dependence Index" vocabulary as **readings within the PSS family**, not separate metrics. Expressed the PSS gates as readings of the existing controls C1–C6 rather than a parallel scheme, and **tightened the §6 control definitions to match** (with §5/§8 references updated for one coherent voice): **C1** restated as a **pure geometric claim** with a **mandatory neighborhood-destroying definition of "shuffled geometry"** (not coordinate renaming — a distance-preserving transform is explicitly excluded); **C5** changed from **background-representation** to a **walls-only** gate; **C4** changed from **homogeneous-pool** to a **matched-motion / matched-local-change** gate. The original background-only (C5) and homogeneous-pool (C4) readings are noted in place as **v0.2** (they require foreground/background identity and LC concept-pools, absent from v0.1's distance-only input). Added an **`E_copy` floor** (`ε_motion`) for numerical stability, an explicit **`ADI = PSS − PSS_action-shuffle`**, and **PSS stratified by the H1 gradient** (interior < near-surface < border) as the test of the specific geometric hypothesis. Scoped PSS as **compatible-with-but-not-evidence-for** active inference. All thresholds remain `[SPECIFY BEFORE FREEZE]`; no value frozen. | PSS spec was drafted before the 2026-07-03 scope correction and carried LC/tier and "two boundaries" vocabulary plus an ill-specified "shuffle" and an unstable ratio. Integrated here aligned to the corrected v0.1 (distance-only geometric-continuity), with the metric's specification errors fixed. Pre-freeze metric integration. |
