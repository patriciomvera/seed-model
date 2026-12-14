# Seed Model

**How little does an organism need to learn from experience?**

Seed began with one simulated eye in a two-dimensional world. The first agent learned to predict how its own movements would change its view. In v0.5, simulated larvae spend energy as they move, catch prey and remember where they last gained energy from food.

## From one eye to five larvae

<picture>
  <source media="(max-width: 740px)" srcset="docs/figures/timeline-mobile.svg">
  <img src="docs/figures/timeline.svg" width="100%" alt="July to December 2026. Seed Model progressed from a single eye predicting its next view to foraging, returning to a feeding site, learning when to turn away from obstacles and adapting after a memory exchange.">
</picture>

**[Explore the timeline on GitHub](docs/PROJECT_TIMELINE.md#from-one-eye-to-five-larvae)** · **[Download the interactive atlas](https://github.com/patriciomvera/seed-model/raw/refs/heads/main/docs/SEED_EXPERIMENT_ATLAS.html)** (HTML, 37 milestones)

Open the downloaded file in a browser. In **Food or obstacle?**, switch one learned association to see why a larva turned at step 37. In **Case E14**, compare two paths after a change to one remembered location.

## [The same path can leave different memories](docs/v0_5/V05_OBS_001_MEMORY_AND_ACTION.md)

**Featured finding · V05-OBS-001 · 2026-12-12.** Two simulated larvae reached the same place after the same captures. Both had full usable reserves. One turned −20° and the other +20°. Their energy histories had changed which place each remembered.

A post hoc analysis identified 11 pairs whose first different command came during a return. We copied just the remembered coordinates in each direction. **All 22 interventions reproduced the other larva’s next movement.** In E14, one such change took a larva from exhaustion at step 398 to survival at 1,024. In E00, different memories coexisted with identical paths for all 1,024 steps.

**Watch the turn.** [Download the replay](https://github.com/patriciomvera/seed-model/raw/refs/heads/main/v0_5/experiments/exp_003_yolk/results/Seed-EXP003.html) and open the HTML file in a browser. Choose **E14 · Memory test**. At step 26, the larva on the left and its copy in the middle differ only in the location they remember. Press **+1** to compare their turns, then **End** to see which one survived. The right panel shows the donor.

[Read the finding and see the paths](docs/v0_5/V05_OBS_001_MEMORY_AND_ACTION.md) · [Inspect all 22 interventions](https://github.com/patriciomvera/seed-model/blob/82496f85eb80b02f3f12012980a3c4b348ad9f12/v0_5/analyses/exp_003_memory/evidence/interventions.csv) · [Questions for complexity, chaos and free will](docs/v0_5/V05_OBS_001_MEMORY_AND_ACTION.md#questions-for-complexity-chaos-and-free-will)

## [When a narrower search takes longer](v0_5/analyses/obstacle_transfer/README.md)

**Exploratory findings · 2026-12-14.** In clear water, G04 took 72 steps to catch its next prey with a newly remembered feeding place. Removing just that place once let the same larva reach the same prey in 35 steps. Across 64 fresh starts, **45 fed again within 64 moves with the place and 62 without it**. Keeping the place and changing how far the larva tried to advance on returns raised the count to 59.

What persisted after obstacles disappeared? In O48 a single food cue changed survival. In G57 an unfinished turn changed how long the larva lived. We found little consistent evidence of avoidance at former barrier sites.

[Compare the G04 paths and read the controls](v0_5/analyses/obstacle_transfer/README.md) · [Download the four offline replays](v0_5/analyses/obstacle_transfer/README.md#watch-the-four-replays-offline)

---

**[EXP-004 · Crossed lines](v0_5/experiments/exp_004_crossed_lines/RESULTS.md)** · At step 512, 60 pairs exchanged memories while staying in their original worlds. Of 120 recipients, 99 recovered quickly, compared with 108 controls. The [separate instinct follow-up](v0_5/analyses/exp_004_instinct/README.md) starts at the same checkpoint and compares which commands control movement.

**v0.5 · From internal reserves to hunting (2026-12-12).** With prey withheld for 64 steps, 10 of 16 solitary larvae survived on the usual reserve. All 16 survived with an extra 0.25 units of energy, whether supplied gradually or up front. In a separate replay of one selected case with prey present from the start, changing only a remembered food location reversed a turn and changed survival.

[EXP-003 results](v0_5/experiments/exp_003_yolk/RESULTS.md) · [Offline replay](v0_5/experiments/exp_003_yolk/results/Seed-EXP003.html) · [Reproduction guide](v0_5/experiments/exp_003_yolk/README.md)

**Next research question · 2026-12-12.** If two larvae hatch together and one feeds earlier, will they face their next prey with different bodies as well as different memories? The current simulations keep body size fixed. We plan to track age, growth, energy and experience separately so researchers can change one part of an organism and measure what follows.

[Development during a lifetime](docs/v0_5/README.md#development-during-a-lifetime) · [Zebrafish comparisons](docs/v0_5/README.md#comparing-seed-with-zebrafish) · [Proposed scope for Seed 1.0](docs/PROJECT_EVOLUTION.md#proposed-scope-for-seed-10)

**What would make Seed ready for 1.0?** An independent researcher could reproduce a reference study, change an organism profile, inspect individual lives and submit the comparison for review. The proposed first release focuses on feeding and development. Migration remains a separate research question.

**v0.5 · First meal (2026-12-12).** Five larvae compete for two moving prey. We moved one prey in front of each larva in turn and followed the group for 1,024 steps. With visible peers and random returns, the designated larva ate first in 12/20 offers versus 4/20 controls. Its survival stayed at 4/20. The set of survivors changed in 17 comparisons, including 14 in which the headcount stayed the same. These comparisons reuse four starting cases.

[EXP-002 results](v0_5/experiments/exp_002_first_meal/RESULTS.md) · [Download the offline replay](v0_5/experiments/exp_002_first_meal/results/Seed-EXP002.html) · [Architecture and world-model comparisons](docs/v0_5/EXP_002_ARCHITECTURE.md) · [v0.5 research record](docs/v0_5/README.md)

**v0.4 closure (2026-11-21).** Seed v0.4 is [CLOSED as a development stage](docs/v0_4/V0_4_CLOSURE.md) by Patricio Vera. Its retained organism uses acquired experience to change decisions and realized movement; autonomous feeding, including sustained hunting in some individuals, was observed. The closure records the specific unmet feeding-performance criterion and evidence limits. [v0.5 planning](docs/v0_5/README.md) now covers counterfactual capacity, learned value of future options and recognition-related behavior among several organisms. See the [evidence and playback review](docs/v0_4/review_2026_11_21/REVIEW.md). Earlier dated entries below preserve their historical status.

## Earlier research notes

> **v0.4 solitary feeding and conditioning completed with an integrity failure (2026-11-08).**
> [EXP-006 findings, local playback and reproduction](v0_4/experiments/exp_006_feeding_conditioning/RESULTS.md)
> retain all 32 fixed bundles and 96 solitary lives. Mechanical records validate,
> but engineering/evaluation probe streams overlap for two bundles. Conditioning
> findings are exploratory; the prospective evidence gate fails and feeding
> remains open. The frozen cohort was neither replaced nor extended. See the
> [explicit provenance audit](v0_4/experiments/exp_006_feeding_conditioning/PROVENANCE_AUDIT.md).

> **Project timeline (2026-11-04).** The
> [sourced chronology](docs/PROJECT_TIMELINE.md) connects the original questions,
> measured findings, changes of direction and external influences. It preserves
> the distinction between proposed capabilities and completed evidence.

> **v0.4 color-association comparison completed (2026-10-17).**
> [EXP-005 findings and playback](v0_4/experiments/exp_005_color_association/RESULTS.md)
> cover 32 counterbalanced bundles, 96 worlds and 192 lives with retained contact
> cost. The explicit sensory/key extension did not show a resolved reserve benefit;
> acquired scoring, action effects and food recognition remain distinct evidence.

> **v0.4 local contact-cost comparison completed (2026-10-17).**
> [EXP-004 findings and playback](v0_4/experiments/exp_004_contact_cost/RESULTS.md)
> cover 32 matched bundles, 64 worlds and 128 lives with the organism unchanged.
> The fixed energetic-contact profile lowered mean restricted reserve; this is
> a total environmental effect, not a learned-recognition result or v0.4 closure.

> **v0.4 food-value and inert-obstacle comparison completed (2026-10-12).**
> [EXP-003 results and reproduction](v0_4/experiments/exp_003_food_value_obstacles/RESULTS.md)
> cover 64 fresh bundles, 768 worlds and 1,536 lives. The organism and earlier
> records remain unchanged. This exploratory comparison does not establish
> learned food recognition or close v0.4.

> **v0.4 formal reserve comparison completed (2026-10-12).**
> [EXP-002 results and reproducibility](v0_4/experiments/exp_002_shared_world_evaluation/RESULTS.md)
> cover 44 fresh bundles, paired reserve uncertainty, planned spatial summaries
> and exploratory dyadic movement. Resources and both pilots remain unchanged;
> completing this comparison does not close v0.4.

> **v0.4 corrected exploratory pilot completed (2026-10-11).** The
> [first design and preregistration draft](docs/v0_4/README.md) studies shared
> resources and space, with and without mutual visibility. Scope and success
> criteria are provisional. [EXP-001 correction and provenance](v0_4/experiments/exp_001_shared_world_pilot/corrected/README.md)
> documents the inherited implementation and its bounded exploratory pilot.
> [Completed results and limitations](v0_4/experiments/exp_001_shared_world_pilot/corrected/RESULTS.md)
> cover 8 bundles, 32 worlds and 48 lives; no formal evaluation was run.

> **Status on 2026-10-10 · v0.3 development stage CLOSED.** See the
> [canonical closure](docs/v0_3/V0_3_CLOSURE.md) for scoped findings, the historical
> EXP-005 reference organism, and supplementary EXP-007 provenance limits.
> Learned hunting and biological equivalence are not demonstrated. No v0.4
> implementation is part of this handoff.

> **Project evolution (2026-10-10).** The original roadmap is preserved below.
> Read the [dated evolution note](docs/PROJECT_EVOLUTION.md) for the actual
> development through v0.3, open research questions, and the configurable-tool
> horizon toward Seed 1.0.

> **Historical v0.3 navigation and status (2026-09-14).** The historical roadmap below is preserved as
> written. At that time, the next design record was [v0.3](v0_3/README.md): **DESIGN DRAFT —
> hypotheses provisional; no experiments implemented or executed; no results.**
> Its canonical scientific design is [docs/v0_3](docs/v0_3/README.md).

> **Seed Model v0.1 tests the smallest action-conditioned predictive loop from which a
> persistent agent may later grow.** It does not attempt to reconstruct a complete world.
> It asks whether an agent can learn the perceptual consequences of its own movement under a
> fixed, partial, morphology-specific sensor.

A minimal, falsifiable test of whether a small agent can learn **action-conditioned
perceptual change** — and whether that predictive difficulty is stratified by the **geometry**
the agent's own movement sweeps through.

> **A *seed model*** is the minimal closed loop in which an agent predicts its next
> observation conditioned on its own action and corrects on the error
> (perceive → predict → act → measure error → correct). It is not yet a predictive model of a
> complete external world; it is the smallest such loop that can grow into one. *What*
> structure the loop must learn is an empirical question — deliberately not part of the
> definition.

**Status:** **v0.1 substrate + predictor phase — CLOSED (2026-07-19).** Pre-registration frozen;
substrate diagnostics complete; predictor trained, validated, and evaluated once on the locked
test split. See **[v0.1 — closed](#v01--closed-2026-07-19)** below and the full learnings in
**[V0_1_CLOSING.md](docs/V0_1_CLOSING.md)**. **v0.2 (the moving world) is next.**
**Compute:** local-first. Colab only when sweeps/seeds demand it.
**Predecessor:** [Lexical Consensus](#relationship-to-lexical-consensus) (the frozen
perceptual encoder is inherited, not retrained).

---

## v0.1 — closed (2026-07-19)

The v0.1 substrate + predictor phase is **closed**. The test split was opened once, blind, and is
not reopened. In brief (full account in **[V0_1_CLOSING.md](docs/V0_1_CLOSING.md)**):

- **The seed's self-prediction works and generalizes.** On the locked test split the predictor
  reaches **PSS 0.61** (validation 0.63; generalization gap 0.02) with materially load-bearing
  action-conditioning (**ADI 0.63**, action-shuffle 2.71×), all seven admissibility gates passed,
  and an encoder bit-identical to the training encoder. The **self** half of individuation holds.
- **H1 is partially supported** (mechanical verdict `h1_partially_supported`): `near_surface` >
  `border` qualifies (+0.30), while `interior` > `near_surface` reverses (−0.25) in all five
  seeds; the full ordering holds in 0/5 seeds.
- **Key learning — the difficulty / action-utility dissociation.** Absolute prediction error
  follows the geometric gradient H1 predicted (interior < near-surface < border), but **PSS does
  not**, because PSS measures where the agent's *own action* helps most, not where the world is
  *hardest*. PSS was not wrong; H1 was operationalized with it while pointing conceptually at
  difficulty, and the two dissociate. This is v0.1's central finding and the axis v0.2 is built to
  separate.
- **Next: v0.2 — the moving world.** Perceptual change is no longer all self-caused, so a residual
  the agent's action cannot explain appears for the first time — the functional birth of the
  self/world boundary.

---

## What v0.1 is about

The center of gravity is the **agent** and its capacity to interpret and adapt — not
exhaustive reconstruction of the world. v0.1 studies the **self side** of that: whether an
agent, moving through a static 2D world under a fixed partial sensor, can learn to predict the
perceptual consequences of its **own movement**, one step ahead, in a frozen latent space.

- **The agent, not the world.** The world stays a static backdrop; what is measured is the
  agent's predictive skill over its own ego-motion. Prediction is a **tool for adaptation**,
  not an end in itself.
- **A partial sensor, not a neutral view.** The agent sees only a first-person *distance
  profile* (a 1D raycast horizon) through a **100° frontal field of view with 64 rays** — a
  specific, morphology-bound window, never a god's-eye picture.
- **Static-world ego-motion as the minimal base case.** Only the agent moves, so every
  transition's difficulty is a property of the **agent–sensor–geometry interaction**. This is
  the honest base case before any non-self change exists.
- **Geometric continuity is the current test.** The registered hypothesis (below) is that
  one-step predictive difficulty is stratified by local geometry: interior easiest,
  near-surface harder, border/occlusion hardest.
- **Future growth.** Later versions break exactly one assumption at a time toward world
  **dynamics**, **memory**, **motivation**, and other **agents** (see the roadmap). v0.1 does
  **not** implement any of those.

**What v0.1 does *not* claim (read before claiming anything).** v0.1 does not implement
adaptation to changing worlds, memory, motivation, self-preservation, planning, or full
self/world individuation. It is not a full world model (in a static world only the viewpoint
moves, not the world), it is not social, and it makes no claim about understanding or meaning.
The claim is narrow, geometric, and measurable.

---

## The central hypothesis (v0.1)

**H1 — Geometric continuity.** On held-out scene layouts, action-conditioned one-step
predictive difficulty is stratified by geometric regime. **Interior** transitions are easiest,
**near-surface** transitions are harder, and **border/occlusion** transitions are hardest.

```
E_interior < E_near_surface < E_border_occlusion
```

Equivalently in skill terms (PSS = 1 − E_model/E_copy):

```
PSS_interior > PSS_near_surface > PSS_border_occlusion
```

**H0.** After adequate training and passage of all admissibility gates, held-out predictive
difficulty does **not** show the registered geometric ordering — flat, negligible, or
reversed. A failed admissibility gate yields `inconclusive`, never support for H0.

H1 may be false, and that is a publishable result, not a failure of the line. The full
hypothesis set, controls, quality gates, metrics, and the mechanical decision table live in
**[PREREGISTRATION.md](docs/PREREGISTRATION.md)** — the only place success is defined.

---

## v0.1 percept and prediction

- **The substrate is the frozen DINOv2-small encoder inherited from Lexical Consensus.** No
  gradients flow into it; no new perceptual representation is learned. The perceptual state is
  the frozen **CLS** embedding (384-D).
- **The percept is a first-person distance profile, encoded.** At each step the agent casts
  64 rays across a 100° forward field of view and observes only the vector of distances to the
  first surface each ray hits. Object and wall identity are never given — walls and objects are
  indistinguishable except by the geometry of the distance profile.
- **The next latent is the encoding of the horizon after one action.** The forward model
  predicts the latent of the agent's *next* first-person view, conditioned on the current
  latent and the action (`current latent + action → next latent`). Prediction and evaluation
  live entirely in the frozen latent space (JEPA-minimal — no pixel reconstruction).
- **No lexical tiers in v0.1.** Because the input carries no visual identity, the Lexical
  Consensus concept tiers are **not present**. v0.1's independent variable is the
  **geometric-continuity regime** (interior / near_surface / border_occlusion). Lexical-tier
  transfer is deferred to **v0.2** (see roadmap).

**Generalization, not memorization.** A static, finite world can be *memorized*, so the
success criterion is **not** low training residual. Success is reduced prediction error on
**held-out complete scene layouts**: the train/test split is made at the **scene-layout
level**, no exact transition seen in training may appear in test, and held-out layouts are
scenes never trained on (PREREGISTRATION §9.2).

---

## Completed substrate diagnostic (context only)

Before any predictor, a substrate diagnostic checked the frozen encoder's geometry over the
horizon strips. It found a **FOV-specific `near_object × rotation` sensitivity effect** under
the 100° sensor morphology: the effect survived angular refinement at 100° but did **not**
generalize to wider FOVs, so it is treated as a **morphology-specific property of the
sensor–render–encoder pipeline, not a universal encoder discontinuity**.

This is **exploratory context only**. It is not part of H1, will not determine predictor
architecture or training, and will not replace the registered interior / near_surface /
border_occlusion analysis. The substrate-diagnostic phase is complete and closed.

---

## Falsification controls (in the repo from day one, not bolted on later)

The confirmatory controls C1–C7 are defined in PREREGISTRATION §10. In brief:

1. **Frozen encoder (C1).** The frozen geometry receives no gradients (verified, logged);
   failure makes the run inadmissible.
2. **Copy-last baseline (C2).** A predict-no-change baseline; the model must beat it by the
   registered global margin (PSS ≥ 0.10) and clear the E_copy dynamic-range floor.
3. **Action shuffle (C3).** Permute action labels while preserving the transition sequence; if
   performance does not degrade, the model is not action-conditioned and v0.1 has failed as a
   forward-model test.
4. **Held-out layouts (C4).** All confirmatory results come from complete unseen layouts.
5. **Regime-label permutation (C5).** The ordinal contrast must not survive permuted regime
   labels — a control on the geometric interpretation.
6. **Action-balanced reporting (C6).** Only the action-balanced estimate determines the H1
   verdict; random-walk action frequency must not drive it.
7. **Exploratory morphology interaction (C7).** `near_object × rotation` may be reported only
   after the registered analysis and only as exploratory.

A result that survives the controls and admissibility gates is a result. One that does not is
a bug wearing a nice figure.

---

## Repository structure

The layer split is the argument: the frozen (inherited) perceptual geometry and the new
predictive layer must never mix, so it stays clear which result came from the inherited
representation and which from the new layer.

```
seed-model/
├── README.md                 # this file
├── PREREGISTRATION.md        # empirical hypotheses/gates/decision table — the primary claim
├── PROTOCOL.md               # north-star / program direction (not a claim)
├── FRAMING.md                # positioning + ethological motivation
├── INSTINCT.md               # executable preinstalled-behavior boundary + emergence-auditability
├── PROBES.md                 # internal diagnostics (decodability probes, not success criteria)
├── BENCHMARKS.md             # external calibration (Two-Room; does not define the claim)
│
└── experiment/
    ├── seed_world/
    │   ├── world.py          # static 2D world, agent, sensor, raycast percept, Scene/DEMO_SCENE
    │   ├── perception.py     # horizon renderer + frozen-encoder interface (DINOv2 on Colab)
    │   ├── instinct.py       # preinstalled random-walk policy (the v0.1 null policy)
    │   ├── diagnostics.py    # substrate diagnostics (smoothness, regime tails, FOV×resolution) — COMPLETE
    │   ├── confirmatory.py   # deterministic layout bank, action bins, eval-transition generator
    │   ├── predictor.py      # ResidualActionForwardModel + metrics + mechanical H1 verdict
    │   ├── predictor_config.py  # frozen config (mirrors PREREGISTRATION §6–§11)
    │   ├── predictor_data.py    # random-walk train replay + eval-transition encoding
    │   ├── train_predictor.py   # five-seed train + validation + artifacts (no test split)
    │   ├── evaluate_predictor.py  # LOCKED final test-split evaluation (guards + verdict)
    │   └── replay_log.py     # JSONL replay logging of experience
    ├── manifests/            # committed layout_manifest.json + evaluation_transition_manifest.json
    ├── tests/                # unit + documentation-consistency tests
    └── colab/                # substrate-gate notebook + swm_v01_predictor.ipynb (train/val)
```

**Layer 1 (the encoder) is a dependency, not a fork.** The frozen encoder is pinned and
verified on load to receive no gradients. Tweaking it would break the bridge to the
predecessor work.

**Confirmatory infrastructure (committed, pre-freeze).** A deterministic bank of **40** scene
layouts (`layout_000` … `layout_039`), split **28 train / 6 validation / 6 test** (the integer
realization of 70/15/15), with `DEMO_SCENE` **excluded** from every split. The continuous
action is discretized into six fixed semantic bins — `left_slow`, `left_fast`, `straight_slow`,
`straight_fast`, `right_slow`, `right_fast` — and a separate deterministic evaluation-transition
generator produces 50 valid transitions per (regime × action-bin) cell (900 per validation/test
layout). Random-walk **training** experience is kept separate from this stratified confirmatory
**evaluation**. All of it is committed as `layout_manifest.json` and
`evaluation_transition_manifest.json` (each with a content SHA-256).

**Final predictor (implemented; freeze in place).** The one fixed action-conditioned
`ResidualActionForwardModel` (current latent + continuous action → next latent, residual) and
its full train / validation / control / locked-test pipeline are implemented (`predictor*.py`).
The preregistration is **FROZEN**. Five-seed **training and validation** run on Colab against
the frozen DINOv2-small encoder (`experiment/colab/swm_v01_predictor.ipynb`); the train-only
`E_copy_floor` and all validation artifacts are produced there. The **test split stays locked**
behind `python -m seed_world.evaluate_predictor … --split test
--confirm-frozen-preregistration`, runnable only after human review — no predictor result is
inspected here.

---

## v0.1 design decisions (already settled, for the record)

- **Static world, only the agent moves.** The cleanest baseline: every residual is, by
  construction, the agent's own un-modeled motion. Anything that moves on its own *later* is
  then unambiguously non-self by contrast.
- **Action = move the viewpoint, not change the world.** v0.1's action is the continuous
  random-walk `(turn, forward)` step; changing the world (planning/control) is out of scope.
- **The headline result of v0.1 is a *held-out* skill that is stratified by geometry.**
  Success looks like the agent predicting its own next view better than copy-last, more easily
  in smooth interiors than at borders — **on layouts it was not trained on**. A zero *training*
  residual would only be memorizing a finite map, which is why everything is reported on
  held-out layouts.

---

## Roadmap (horizon, not promises)

> **Historical roadmap.** These entries record the original research horizon,
> not the delivered scope of each version. See the
> [2026-10-10 addition](docs/PROJECT_EVOLUTION.md) for the subsequent development.

Each step inherits the previous machinery and breaks exactly one assumption.

- **v0.1 — ego-motion prediction (distance-only substrate).** The agent learns which part of
  perceptual change is caused by its own movement. Self/world *individuation* is not yet
  claimed — in a static world nothing changes without the agent moving. v0.1 builds the base.
  *(this repo)*
- **v0.2 — lexical-tier transfer (tiered visual content).** Build visual material organized by
  the Lexical Consensus tiers into the world and read prediction error out *per tier* — the
  full "the geometry that names also anticipates" test. Requires tiered content deferred from
  v0.1.
- **v0.3 — world dynamics.** Objects that move on their own. Residuals remaining *after*
  ego-motion prediction become the first candidates for non-self change — where self-vs-world
  individuation actually begins.
- **v0.4 — the second fold.** A second agent, whose residual is non-physical *and* reactive.
  The first heartbeat of the social.
- **Beyond — consensus and its ceiling.** Two agents stabilizing a shared reference across
  distinct geometries, with a predicted geometric ceiling on mutual intelligibility.

---

## Relationship to Lexical Consensus

Lexical Consensus measured what can be *acquired* under a frozen perceptual geometry, and
showed the limit was set by the geometry of the perceptual substrate. Seed Model asks the
adjacent question on the time axis: can a small agent learn action-conditioned perceptual
change under a fixed, partial sensor? Same frozen substrate (encoder weights), same
falsification discipline. The lexical concept tiers are **not** retested in v0.1; they re-enter
only in v0.2, as a new dependent variable on tiered visual content.

---

## Literary throughline

Each paper in this line carries one public-domain literary companion, used to *illustrate* —
never to argue.

- **Lexical Consensus → Lewis Carroll.** "Jabberwocky" (1871) supplied *material*: invented
  nonsense words standing in for novel labels to be grounded.
- **Seed Model → Edwin A. Abbott.** *Flatland* (1884) supplies *framing*: a being whose
  substrate admits only a partial perceptual geometry perceives a passing form as an
  inexplicable residual it can **detect** but cannot fully **represent**. Abbott's figures are
  illustrative devices for the *geometry-bounds-prediction* idea — not stimuli, not evidence.

Carroll was an *input*; Abbott is a *lens*.

---

## Explore and reproduce the experiments

Start with the [version guide](docs/README.md) to find each study’s design, results and limitations. The [experiment atlas](docs/SEED_EXPERIMENT_ATLAS.html) and [EXP-003 replay](v0_5/experiments/exp_003_yolk/results/Seed-EXP003.html) work offline. On GitHub, use **Download raw file** and open the saved HTML file in a browser.

To reproduce the memory comparison, follow the [EXP-003 reproduction guide](v0_5/experiments/exp_003_yolk/README.md) for the original runs and the [memory analysis guide](v0_5/analyses/exp_003_memory/README.md) for the follow-up interventions.

For the v0.1 tests, use Python 3.12 with NumPy, Pillow, Matplotlib, PyTorch and `pytest==8.4.2`. The replay test compares nested coordinates using `pytest.approx`, which rejects that input in pytest 9.2.0. Run the suite from the repository root.

```bash
cd experiment && python -m pytest -q
```

---

## Author

Single-author work. This repository and the resulting paper are the sole intellectual
contribution of the author, continuing the line of inquiry opened in Lexical Consensus.

## Citing

If you build on this work, please cite both the Seed Model paper (forthcoming) and its
predecessor, Lexical Consensus.

## Acknowledgments

This work was inspired in part by Eva Meijer's writing on communication across distinct
*Umwelten*. Those ideas shaped the framing; the empirical claims, the experimental design, and
their evaluation are the author's own.

## License

Seed Model is released under the [MIT License](LICENSE).
