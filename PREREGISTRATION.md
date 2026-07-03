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
| **Proxy limitation** | Latent error conflates encoder fidelity with dynamics learnability — disentangled by C1. | Requires v0.2 tiered content; not measurable on v0.1's identity-free input. | Border jumps may be encoder artifacts if "background" lacks a stable representation — gated by C5. |

---

## 6. Controls and baselines (mandatory; committed with the code, not added post hoc)

- **C1 — Shuffled geometry.** Re-run with the latent geometry permuted/randomized. The
  stratum effect (continuity gradient) **must vanish**. If it survives, the effect is an
  artifact of the setup, not of the geometry, and H1's geometric interpretation is
  invalidated *regardless* of how clean the raw gradient looks.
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

A run is admissible — *before its stratum results are examined* — only if all hold:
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
