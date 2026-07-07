# Seed World Model

A minimal, falsifiable test of whether the perceptual geometry that bounds *naming*
also bounds *prediction*.

> **A *seed world model*** is the minimal closed loop in which an agent predicts its
> next observation conditioned on its own action and corrects on the error
> (perceive → predict → act → measure error → correct). It is not yet a predictive
> model of an external world; it is the smallest such loop that can grow into one.
> *What* structure the loop must learn is an empirical question — deliberately not
> part of the definition.

**Status:** v0.1 — pre-registration and scaffolding. No results yet.
**Compute:** local-first. Colab only when sweeps/seeds demand it.
**Predecessor:** [Lexical Consensus](#relationship-to-lexical-consensus) (frozen perceptual geometry is inherited, not retrained).

---

## Documentation map

Each document has one job; the split *is* the argument (see
[Repository structure](#repository-structure)). Start with the preregistration — it is the
only place success is defined.

- **[PREREGISTRATION.md](PREREGISTRATION.md)** — empirical hypotheses, gates, falsification
  criteria. **The primary claim**; defines success (PSS / ADI / the H1 gradient). *(freeze
  discipline)*
- **[PROTOCOL.md](PROTOCOL.md)** — north-star / program direction. Ambition as direction,
  never a claim in a paper.
- **[FRAMING.md](FRAMING.md)** — positioning and ethological motivation (phylogeny frozen /
  ontogeny learned), stated with caveats.
- **[INSTINCT.md](INSTINCT.md)** — executable boundary on preinstalled behavior
  (`instinct.py`) + emergence-auditability.
- **[PROBES.md](PROBES.md)** — internal diagnostics (linear-decodability probes).
- **[BENCHMARKS.md](BENCHMARKS.md)** — external calibration (Two-Room).

Three honest lines to carry while reading:

- **Two-Room is external calibration, not the primary claim.**
- **Probes are internal diagnostics, not success criteria** — recoverability = decodability,
  not causal use.
- **Planning (B01-C/D) is future work outside v0.1.**

*(2026-07-07: added PROBES.md and BENCHMARKS.md, and this map.)*

---

## What this is

A single agent, with a **frozen perceptual geometry** inherited intact from Lexical
Consensus, moving in a **static 2D world**, learning to **predict the next latent
percept conditioned on its own action**, and measuring the structure of its
prediction error.

That is the whole of v0.1. One agent. Nothing moves but the agent. One-step
prediction. It is deliberately the smallest closed loop that can still grow:
perceive → predict next latent → act → measure error → correct.

## What this is *not* (read before claiming anything)

- **Not a full world model.** In a static world, LeCun's first criterion (predict the
  evolution of a system) is trivial because nothing evolves, and his second (predict
  under control of action and its effects on the environment) is only half-present:
  the action changes the agent's *viewpoint*, not the *world*. v0.1 is, stated
  honestly, an **action-conditioned forward model of observation over a static
  scene** — the degenerate-but-valid base case on which environment dynamics (v0.2)
  and action-on-environment (v0.3) mount without re-architecting.
- **Not social.** There is no second agent in v0.1. No claim about recognizing a
  peer, communication, or "the other" belongs to v0.1 results. That is the roadmap,
  not this paper.
- **Not a claim about understanding, meaning, or cognition.** The claim is narrow,
  geometric, and measurable. Keep it that way.

---

## The central hypothesis

**H1 — Geometry bounds prediction (two milestones, one frozen geometry).**
The through-line: the same frozen perceptual geometry that governed what Lexical
Consensus could *name* also governs what a forward model built on it can *anticipate*.
**"Same frozen geometry" means the same encoder *weights*, not the same input** (see
[v0.1 percept construction](#v01-percept-construction); PREREGISTRATION §1.5). The claim
is asked at two milestones:

- **v0.1 — geometric continuity.** With the agent seeing only first-person *distance
  profiles* (no visual identity), one-step predictive accuracy is bounded by the **local
  continuity of the perceptual manifold under ego-motion**: smooth interiors easiest,
  near-surface harder, object/occlusion borders hardest. Framing question: *can
  prediction begin before objects have names?*
- **v0.2 — lexical-tier transfer.** With tiered visual content in the world, the Lexical
  Consensus perceptual-coherence gradient (native easiest; coherent overextensions still
  learnable; far-disjunctive toward chance) also governs one-step predictive accuracy. In
  one sentence: *the same geometry that decides what can be named decides what can be
  anticipated.*

This is novel only because no prior work inherited this exact geometry. The prediction
mechanism itself (forward models, efference copy / corollary discharge, latent
prediction) is old and well known — it is **not** the contribution. The contribution is
the demonstration that predictive accuracy is *bounded by the inherited geometry*.

H1 may be false. It is entirely possible that naming and predicting are bounded by
*different* geometric structure. That outcome is not a failure of the project — it is
a publishable dissociation (perceptual Umwelt ≠ predictive Umwelt). The point of v0.1
is to find out which world we live in.

If that dissociation holds, it may be the *headline* rather than a fallback: perceptual
geometry could bound **naming** through category *separability* but bound **prediction**
through local *continuity* of the manifold — two related but distinct boundaries on one
substrate. That would be a more interesting result than a clean monotonic transfer, and
the paper should be ready to lead with it.

---

## v0.1 percept construction

H1 is only testable once it is precise *what the agent perceives* and *what "the next
latent" is*. Without it, the claim that geometry bounds prediction is unevaluable.

- **The substrate is the same frozen encoder weights as Lexical Consensus.** No gradients
  flow into it; no new perceptual representation is learned. What changes between
  milestones is the *input*, not the weights.
- **The percept is a first-person distance profile, encoded.** At each step the agent
  casts rays across a forward field of view and observes only the vector of distances to
  the first surface each ray hits (SCHEMA.md). That distance profile is rendered to a
  horizon strip and passed through the frozen encoder; the agent's perceptual state is
  that frozen latent. Object and wall identity are never given — walls and objects are
  indistinguishable except by the geometry of the distance profile.
- **The next latent is the encoding of the horizon after one action.** The forward model
  predicts the latent of the agent's *next* first-person view, conditioned on the current
  latent and the action (move / turn the viewpoint). Prediction and evaluation live
  entirely in the frozen latent space (JEPA-minimal — no pixel reconstruction).
- **No lexical tiers in v0.1; they enter in v0.2.** Because the v0.1 input carries no
  visual identity, the Lexical Consensus concept tiers (native / coherent-overextension /
  far-disjunctive) are not present. v0.1's independent variable is instead the
  **geometric-continuity stratum** (interior / near-surface / border). The tiers re-enter
  only in v0.2, when tiered visual content is built into the world and prediction error is
  read out *per tier*.

**Generalization, not memorization.** A static, finite world can be *memorized*:
state–action–next-state lookup drives training error to zero without any predictive
structure. Therefore the success criterion is **not** low training residual. Success is
**reduced prediction error on held-out configurations** — held-out trajectories,
held-out positions, held-out scene layouts, and (where the design allows) held-out
objects (and, in v0.2, concept pairs). To shut the memorization door properly, the train/test split
is made at the **scene-layout level**, not only at the transition level: no exact
state–action–next-state transition seen in training may appear in test, and held-out
layouts are scenes the agent never trained on at all. A model that only fits seen
transitions has not learned a forward model; it has learned the map.

---

## Pre-registration (fill and freeze *before* running anything)

Following the proxy discipline of the predecessor work. Do not inspect results until
all five fields are committed to git.

The v0.1 fields below are the **geometric-continuity** form of H1; the v0.2
lexical-tier form is registered in PREREGISTRATION.md (§5).

| Field | H1 (v0.1 — geometric continuity) |
|---|---|
| **Construct** | Predictability of a percept as a function of its local continuity in the frozen perceptual geometry. |
| **Proxy** | One-step prediction error in the frozen latent space (latent cosine distance / MSE between predicted and actual next latent), stratified by **geometric-continuity stratum** (interior / near-surface / border). |
| **Expected direction** | Error lowest for smooth interiors, intermediate near surfaces, highest at object/occlusion borders — the geometry's local-continuity gradient, read out on the time axis. |
| **Falsification criterion** | If error does **not** track the continuity strata — flat across strata after adequate training, surviving the shuffled-geometry control — H1 fails. |
| **Proxy limitation** | Latent error conflates encoder fidelity with dynamics learnability. Must be disentangled by the shuffled-geometry control below. |

**Abandonment criterion (write it down, honor it).**
We drop H1 if prediction error is flat across geometric-continuity strata after
adequate training *and* that flatness survives the shuffled-geometry control — i.e. the
structure we hoped to find is not there, and what structure exists is not geometric.

---

## Falsification controls (in the repo from day one, not bolted on later)

1. **Shuffled geometry.** Re-run the whole pipeline with the latent space permuted /
   randomized. If the stratum effect (continuity gradient) survives, it is an artifact
   of the setup, not of the geometry. The effect *must* vanish here for H1 to mean anything.
2. **Dumb baseline.** A copy-last-latent predictor (predict that the next latent
   equals the current one). The model must beat it clearly, or we are not measuring
   prediction — we are measuring a static scene holding still.
3. **Sought null result.** The regime where the geometry *caps* predictability no
   matter how long we train — the mirror of Lexical Consensus's boundary on what is
   acquirable without representational adaptation. Finding this floor is as important
   as finding the capability.
4. **Homogeneous-pool evaluation.** Inherited from the predecessor: evaluate against
   pools matched for confounds so that "predictable" cannot be a stand-in for
   "frequent" or "easy."
5. **Background-representation gate.** Verify that "background / empty" occupies a
   stable, coherent region of the latent space before trusting any border measurement;
   otherwise border jumps are encoder artifacts, not geometry.
6. **Action-shuffle.** Randomly permute the action labels while preserving the latent
   transition sequence, then re-evaluate. If performance does **not** degrade, the model
   is not action-conditioned — it has learned an unconditioned sequence/continuity
   predictor, and v0.1 has failed as a *forward-model* test. The whole v0.1 claim is
   `current latent + action → next latent`, so the action must be shown to matter.

A result that survives controls 1–6 is a result. One that does not is a bug wearing a
nice figure.

---

## Repository structure

The split below is not bureaucracy — **it is the argument**. The frozen geometry and
the new dynamics must never mix, because the entire thesis depends on being able to
say which result came from the inherited representation and which from the new
predictive layer.

```
seed-world-model/
├── README.md                  # this file
├── PREREGISTRATION.md         # empirical hypotheses/gates/falsification — the primary claim
├── PROTOCOL.md                # north-star / program direction (not a claim)
├── FRAMING.md                 # positioning + ethological motivation
├── INSTINCT.md                # executable preinstalled-behavior boundary + emergence-auditability
├── PROBES.md                  # internal diagnostics (decodability probes, not success criteria)
├── BENCHMARKS.md              # external calibration (Two-Room; does not define the claim)
│
├── geometry/                  # LAYER 1 — INHERITED, FROZEN, DO NOT RETRAIN
│   ├── README.md              # provenance: which Lexical Consensus artifact, which commit
│   └── encoder/               # the frozen perceptual encoder + latent space
│                              # imported as a pinned dependency / submodule, not copied loosely
│
├── world/                     # LAYER 2 — NEW
│   ├── env_2d.py              # static 2D world; agent with a local visual field
│   ├── action.py              # the agent's action = move the viewpoint (v0.1)
│   └── render.py              # for the live demo / figures
│
├── model/                     # LAYER 2 — NEW
│   ├── forward_model.py       # predict next latent | current latent, action  (JEPA-minimal)
│   └── corollary.py           # ego-motion discounting (subtract the self)
│
├── eval/
│   ├── tiers.py               # the Lexical Consensus concept tiers, reused verbatim (v0.2)
│   ├── controls.py            # shuffled geometry, copy-last baseline, homogeneous pools
│   └── residual.py            # structure of the prediction residual
│
├── experiments/
│   └── e01_gradient_transfer/ # H1: does the acquisition gradient transfer to prediction?
│
└── figures/                   # regenerated from raw data only — no manual steps
```

**Layer 1 is a dependency, not a fork.** Pin it to a specific Lexical Consensus
commit/release and verify on load that no gradients flow into it. If you ever find
yourself "tweaking the encoder a little," stop — that breaks the bridge between the
two papers.

---

## v0.1 design decisions (already settled, for the record)

- **Static world, only the agent moves.** Gives the cleanest possible baseline: every
  residual is, by construction, the agent's own un-modeled motion. Anything that moves
  on its own *later* is then unambiguously non-self by contrast.
- **Action = move the viewpoint, not change the world.** This is the branch that grows
  toward the social (a second agent is, to the first, exactly the part of the world
  that changes without the first having moved). The planning/control branch
  (action-changes-world) is explicitly out of scope for v0.1.
- **The headline result of v0.1 is a *held-out* residual that goes to *zero*.**
  Counter-intuitive and worth stating plainly: success looks like the agent learning to
  subtract itself until a static scene stops surprising it — **on configurations it was
  not trained on**. Two confounds must be ruled out for this to mean anything: a zero
  residual is indistinguishable from "an agent that predicts nothing" (so the **central
  figure is the residual *curve*** — error falling and then stalling at a
  geometry-imposed floor, not a single snapshot), and a zero *training* residual is
  indistinguishable from memorizing a finite map (so the residual is reported on
  held-out configurations, never on training transitions).

---

## Roadmap (horizon, not promises)

Each step inherits the previous machinery and breaks exactly one assumption.

- **v0.1 — ego-motion subtraction (distance-only substrate).** The agent learns which
  part of perceptual change is caused by its own movement, and subtracts it. Self/world
  *individuation* is not yet claimed here — in a static world nothing changes without the
  agent moving, so there is no non-self change to individuate against. v0.1 builds the
  base; it does not complete the distinction. *(this repo)*
- **v0.2 — lexical-tier transfer (tiered visual content).** Build visual material
  organized by the Lexical Consensus tiers into the world and read prediction error out
  *per tier* — the full "the geometry that names also anticipates" test. Requires tiered
  content (textures/images and their frozen-latent encodings); the piece deferred from
  v0.1.
- **v0.3 — world dynamics.** Objects that move on their own. Residuals that remain *after*
  ego-motion subtraction become the first candidates for non-self change — this is where
  self-vs-world individuation actually begins. First real test of "predict the evolution
  of the environment."
- **v0.4 — the second fold.** A second agent. The first must distinguish it from a
  passive object: its residual is **non-physical *and* reactive** (it changes in
  response to what the first agent does). This is the first heartbeat of the social,
  and it presupposes v0.1 through v0.3 are solid.
- **Beyond — consensus and its ceiling.** Two agents stabilizing a shared reference
  across distinct geometries, with a predicted **geometric ceiling** on mutual
  intelligibility (the overlap of their perceptual substrates). This is where the
  inherited "frozen geometry" assumption would finally have to be relaxed — and that
  is a different research program, named here only so we know which way we are facing.

---

## Relationship to Lexical Consensus

Lexical Consensus measured what can be *acquired* under frozen perceptual geometry,
and showed the limit was set by the geometry of the perceptual substrate — not by
semantic relatedness, and not by the metric used to define concept tiers. Seed World
Model asks the adjacent question on the time axis: is what can be *predicted* bounded
by the same geometry? Same frozen substrate (encoder weights), same falsification
discipline; the concept tiers re-enter in v0.2 — a new dependent variable.

---

## Literary throughline

Each paper in this line carries one public-domain literary companion, used to
*illustrate* — never to argue.

- **Lexical Consensus → Lewis Carroll.** "Jabberwocky" (1871) supplied *material*:
  invented nonsense words standing in for novel / far-disjunctive labels to be
  grounded.
- **Seed World Model → Edwin A. Abbott.** *Flatland* (1884) supplies *framing*: the
  governing image of a frozen perceptual geometry and its limit. A being whose
  substrate admits only two dimensions perceives a sphere passing through its plane as
  an inexplicable circle that appears, swells, shrinks, and vanishes — a residual it
  can **detect** but cannot **represent**. Abbott's figures appear here as
  illustrative / expository devices for the *geometry-bounds-prediction* idea — not as
  stimuli, and not as evidence for any claim about dimensionality.

The asymmetry is intentional and honest: Carroll was an *input*, Abbott is a *lens*.
Together they mark the two fronts of the program — Carroll for the boundary of
*naming*, Abbott for the boundary of *predicting*.

---

## How to run (placeholder)

Local, Python. Environment and entry points to be added with the first experiment.
Keep every run reproducible from a fixed seed and a committed config; figures
regenerate from raw outputs with no manual editing.

```bash
# coming with experiments/e01_gradient_transfer/
```

---

## Author

Single-author work. This repository and the resulting paper are the sole intellectual
contribution of the author, continuing the line of inquiry opened in Lexical Consensus.

## Citing

If you build on this work, please cite both the Seed World Model paper (forthcoming)
and its predecessor, Lexical Consensus.

## Acknowledgments

This work was inspired in part by Eva Meijer's writing on communication across
distinct *Umwelten* — the notion of a "middle ground" between beings that do not share
a perceptual world. Those ideas shaped the framing of this research program. The
empirical claims, the experimental design, and their evaluation are the author's own;
the inspiration is gratefully acknowledged, the evidence is independently measured.

## License

*(to be added — choose before the repo goes public; permissive (MIT/Apache-2.0) is
the usual default for research code you want others to replicate.)*
