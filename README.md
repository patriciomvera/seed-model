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

**H1 — One geometry, two boundaries.**
The perceptual-coherence gradient that governs *lexical acquisition* in Lexical
Consensus (native categories easiest; coherent overextensions still learnable;
arbitrary far-disjunctive concepts degrading toward chance) also governs
*one-step predictive accuracy* in an action-conditioned forward model built on the
**same frozen geometry**.

In one sentence: the same geometry that decides what can be *named* decides what can
be *anticipated*.

This is novel only because no prior work inherited this exact gradient. The
prediction mechanism itself (forward models, efference copy / corollary discharge,
latent prediction) is old and well known — it is **not** the contribution. The
contribution is the *transfer of the gradient across the representation/dynamics
boundary*, and the demonstration that it is bounded by geometry.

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
latent" is*. This section pins that down; without it, the claim that the acquisition
gradient transfers to a forward model is unevaluable.

- **The substrate is the same frozen latent space as Lexical Consensus.** The 2D world
  is populated with visual content whose latent representation is produced by the
  inherited frozen encoder (or retrieved from the cached embedding table). No new
  perceptual representation is learned.
- **The percept is a local view.** At each step the agent observes a local window of the
  scene; its perceptual state is the frozen-latent encoding of that window.
- **The next latent is the encoding of the window after one action.** The forward model
  predicts the latent of the agent's *next* local view, conditioned on the current
  latent and the action taken. Prediction and evaluation live entirely in the frozen
  latent space (JEPA-minimal — no pixel reconstruction).
- **Tiers enter through scene content, not through the dynamics.** The Lexical Consensus
  concept tiers — native categories, coherent overextensions, (optionally
  mid-disjunctive,) far-disjunctive content — control *which kinds of visual content*
  appear along the agent's trajectory. The forward model's prediction error is then read
  out *per tier*. This is the operational bridge by which a gradient measured for
  *acquisition* can be measured again for *prediction*.

**Generalization, not memorization.** A static, finite world can be *memorized*:
state–action–next-state lookup drives training error to zero without any predictive
structure. Therefore the success criterion is **not** low training residual. Success is
**reduced prediction error on held-out configurations** — held-out trajectories,
held-out positions, held-out scene layouts, and (where the design allows) held-out
objects and concept pairs. To shut the memorization door properly, the train/test split
is made at the **scene-layout level**, not only at the transition level: no exact
state–action–next-state transition seen in training may appear in test, and held-out
layouts are scenes the agent never trained on at all. A model that only fits seen
transitions has not learned a forward model; it has learned the map.

---

## Pre-registration (fill and freeze *before* running anything)

Following the proxy discipline of the predecessor work. Do not inspect results until
all five fields are committed to git.

| Field | H1 |
|---|---|
| **Construct** | Predictability of a percept as a function of its position in the frozen perceptual geometry. |
| **Proxy** | One-step prediction error in the frozen latent space (latent cosine distance / MSE between predicted and actual next latent), stratified by the **same concept tiers** used in Lexical Consensus. |
| **Expected direction** | Error lowest for native-category content, intermediate for coherent overextensions, highest (toward a geometry-set floor) for arbitrary far-disjunctive content — the acquisition gradient, re-expressed on the time axis. |
| **Falsification criterion** | If error does **not** track the perceptual-coherence tiers — flat across tiers after adequate training, or tracking *semantic* relatedness rather than *perceptual* distance — H1 fails. (Direct echo of the Lexical Consensus perceptual-vs-semantic dissociation.) |
| **Proxy limitation** | Latent error conflates encoder fidelity with dynamics learnability. Must be disentangled by the shuffled-geometry control below. |

**Abandonment criterion (write it down, honor it).**
We drop H1 if prediction error is flat across perceptual tiers after adequate
training *and* that flatness survives the shuffled-geometry control — i.e. the
structure we hoped to find is not there, and what structure exists is not geometric.

---

## Falsification controls (in the repo from day one, not bolted on later)

1. **Shuffled geometry.** Re-run the whole pipeline with the latent space permuted /
   randomized. If the tier effect survives, it is an artifact of the setup, not of
   the geometry. The effect *must* vanish here for H1 to mean anything.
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
├── PREREGISTRATION.md         # the five fields, frozen, git-dated before any run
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
│   ├── tiers.py               # the Lexical Consensus concept tiers, reused verbatim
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

- **v0.1 — ego-motion subtraction.** The agent learns which part of perceptual change
  is caused by its own movement, and subtracts it. Self/world *individuation* is not yet
  claimed here — in a static world nothing changes without the agent moving, so there is
  no non-self change to individuate against. v0.1 builds the base; it does not complete
  the distinction. *(this repo)*
- **v0.2 — world dynamics.** Objects that move on their own. Residuals that remain *after*
  ego-motion subtraction become the first candidates for non-self change — this is where
  self-vs-world individuation actually begins. First real test of "predict the evolution
  of the environment."
- **v0.3 — the second fold.** A second agent. The first must distinguish it from a
  passive object: its residual is **non-physical *and* reactive** (it changes in
  response to what the first agent does). This is the first heartbeat of the social,
  and it presupposes v0.1 and v0.2 are solid.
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
by the same geometry? Same frozen substrate, same tiers, same pre-registration and
falsification discipline — a new dependent variable.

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
