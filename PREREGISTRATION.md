# Seed World Model v0.1 — Pre-Registration

**Version:** 0.1-draft
**Status:** NOT YET FROZEN. This document becomes binding at the git commit that
removes every `[SPECIFY BEFORE FREEZE]` marker below. No experimental run, and no
inspection of any tier-stratified result, may precede that commit.
**Predecessor:** Lexical Consensus (frozen perceptual geometry and concept tiers
inherited verbatim).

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

## 2. Scope

**In scope (v0.1).** A single agent with the inherited frozen perceptual geometry, in
a static 2D world, whose action is to move its viewpoint, learning to predict the next
latent percept conditioned on its action (one-step), with ego-motion subtracted
(corollary discharge). The dependent variable is the structure of its prediction error.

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

---

## 3. Hypotheses

**H1 (primary).** The perceptual-coherence gradient that bounds lexical acquisition
also bounds one-step predictive accuracy, on the same frozen geometry.
*Registered prediction:* monotonic ordinal prediction error,
`native < coherent-overextension < far-disjunctive`.

**H1-dissociation (registered sub-prediction; inherits Lexical Consensus's strongest
control).** Where perceptual distance and semantic relatedness disagree, prediction
error tracks **perceptual** distance, not semantic relatedness.

**H1-border (registered sub-prediction).** At object/background transitions (occlusion
edges), some otherwise-nameable categories will show elevated prediction error —
*nameable-but-not-locally-predictable* cases — indicating that naming and predicting
are bounded by **related but distinct** geometric properties (category *separability*
vs local *continuity* of the manifold). This is the dissociation outcome the author
considers most probable.

**H0.** Prediction error is independent of perceptual tier (flat), or tracks a
non-geometric variable (e.g. frequency, semantic relatedness) that survives the
geometry controls in §6.

---

## 4. Variables

- **Independent variable:** perceptual tier — native / coherent-overextension /
  far-disjunctive — inherited verbatim from Lexical Consensus, not redefined.
- **Dependent variable:** one-step prediction error in the frozen latent space.
  - Primary metric: latent cosine distance between predicted and actual next latent.
  - Secondary metric: latent MSE. `[SPECIFY BEFORE FREEZE: confirm primary/secondary]`
- **Stratification:** by tier (all hypotheses); additionally by region
  (object-interior vs object-border) for H1-border.

---

## 5. The five fields

| Field | H1 | H1-dissociation | H1-border |
|---|---|---|---|
| **Construct** | Predictability of a percept as a function of its position in the frozen geometry. | Whether the predictability boundary is *perceptual* or *semantic*. | Whether the predicting-boundary coincides with or diverges from the naming-boundary. |
| **Proxy** | One-step latent prediction error, stratified by tier. | Prediction error on a stimulus set where perceptual and semantic distance are deliberately decorrelated. | Prediction error at object-interior vs object-border regions, for matched nameable categories. |
| **Expected direction** | Error rises monotonically across tiers. | Error follows perceptual distance; semantic distance adds no predictive power once perceptual distance is controlled. | Border error > interior error for categories that are well-separated (nameable) but cross discontinuously under motion. |
| **Falsification criterion** | Error flat across tiers after adequate training, surviving the shuffled-geometry control. | Error tracks semantic relatedness rather than perceptual distance. | No interior/border gap, or the gap is uncorrelated with manifold continuity. |
| **Proxy limitation** | Latent error conflates encoder fidelity with dynamics learnability — disentangled by C1. | Tier construction may carry residual confounds — addressed by C4. | Border jumps may be encoder artifacts if "background" lacks a stable representation — gated by C5. |

---

## 6. Controls and baselines (mandatory; committed with the code, not added post hoc)

- **C1 — Shuffled geometry.** Re-run with the latent geometry permuted/randomized. The
  tier effect **must vanish**. If it survives, the effect is an artifact of the setup,
  not of the geometry, and H1's geometric interpretation is invalidated *regardless* of
  how clean the raw gradient looks.
- **C2 — Dumb baseline.** A copy-last-latent predictor. The model must beat it by a
  pre-set margin `[SPECIFY BEFORE FREEZE]`; otherwise we are measuring a static scene
  holding still, not prediction.
- **C3 — Sought null.** The regime where geometry caps predictability no matter how long
  we train — the mirror of Lexical Consensus's boundary on what is acquirable without
  representational adaptation. Locating this floor is a registered objective, not a
  disappointment.
- **C4 — Homogeneous-pool evaluation.** Evaluate against pools matched for frequency and
  related confounds, so "predictable" cannot stand in for "frequent" or "easy."
- **C5 — Background-representation gate.** Before trusting any border measurement, verify
  that "background / empty" occupies a stable, coherent region of the latent space. If
  "nothing" is merely noisy absence, border jumps are encoder artifacts and H1-border is
  uninterpretable until fixed.
- **C6 — Action-shuffle.** Randomly permute the action labels while keeping the latent
  transition sequence intact, and re-evaluate. If performance does **not** degrade, the
  model is not using action-conditioning — it has learned an unconditioned sequence
  predictor, and v0.1 has failed as a *forward-model* test (the whole claim is
  `current latent + action → next latent`). Cheap, decisive, and directly tied to what
  v0.1 asserts.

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
  is fixed and committed before training. `[SPECIFY BEFORE FREEZE: which axes are held
  out — layouts, objects, concept pairs]`
- **"Adequate training" — defined operationally to prevent under-training masquerading as
  a geometry floor:** training continues until validation error plateaus under criterion
  `[SPECIFY BEFORE FREEZE: e.g. < X% improvement over Y steps]`.

---

## 8. Outcome-neutral quality gates

A run is admissible — *before its tier results are examined* — only if all hold:
1. The frozen geometry received no gradients (verified, logged).
2. The model beats the C2 dumb baseline by the pre-set margin.
3. The model degrades under the C6 action-shuffle (i.e. it is genuinely
   action-conditioned).
4. The C5 background-representation check passes.
5. Training reached the defined plateau, and all reported error is on the committed
   held-out split.

A run failing any gate is fixed and re-run; its tier results are not interpreted.

---

## 9. Decision table — every outcome is planned

| Observed outcome | Interpretation | Action (none is "abandon the line") |
|---|---|---|
| Monotonic gradient; vanishes under C1 shuffle | H1 supported — ordinal transfer of the gradient to prediction | Report as primary result |
| Gradient **and** error tracks perceptual (not semantic) distance | Strong H1 — one geometric substrate, two faculties | Headline finding |
| Partial gradient **with** interior/border dissociations | Two *related but distinct* boundaries (separability vs continuity) | Reframe paper around the dissociation — the most-expected outcome |
| Flat across tiers, after adequate training, surviving C1 | **H1 falsified** — naming and predicting do **not** share a geometric boundary | Positive finding; report it; next version asks *why* |
| Error floors at *all* tiers (task too easy for v0.1) | v0.1 underpowered to express the gradient | Methodological contribution stands; move the gradient test to v0.2 (dynamics) |
| Tier effect **survives** C1 shuffle | Artifact, not geometry | Geometric claim withheld; debug pipeline before any interpretation |

Note that the third and fourth rows — the ones an unguarded mind would most want to
soften into "the effect is just subtle" or "it'll show up later" — are exactly the ones
this table fixes in advance, so they cannot be softened after the fact.

---

## 10. What is NOT pre-registered

Any analysis not specified above is **exploratory** and will be labeled as such in the
paper. Explicitly flagged as exploratory if they arise: anything concerning a second
agent, environment dynamics, or concept formation. Exploratory findings may motivate the
next pre-registration; they do not count as confirmation of H1.

---

## 11. Amendments (append-only)

Any change after the freeze commit is recorded here with date and rationale. The frozen
text above is never edited; amendments only add.

| Date | Change | Rationale |
|---|---|---|
| — | — | — |
