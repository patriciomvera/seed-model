# PROTOCOL — North-Star Drawer

**Status:** Speculative / non-empirical framing. Nothing in this document is a result, a
measurement, or a registered claim.

This is **not** an experimental protocol. It is the standing protocol for *how the
program holds ambition*: the drawer where program-level direction is written down **so
that it can inform the work without contaminating the papers.**

**Relationship to the empirical work.** `PREREGISTRATION.md` is the falsifiable spine —
every claim there is committed in advance and answerable by a test. This document is its
counterweight. If a line here ever needs to become a claim, it **leaves this drawer**, is
posed as a falsifiable hypothesis, and is pre-registered before any run. Until then it is
a north star: it tells us which way we are facing, not what is true.

**How to read it.**
- Living notes, appended and dated. The tone matches the rest of the repo; the epistemic
  status does not. Treat every entry as *direction*, never *evidence*.
- The same discipline that keeps "alive," "conscious," and "understands" out of the
  empirical claims keeps them out of here **as claims** too. Ambition is allowed;
  smuggling it into a paper is not.

---

## 2026-07-03 — Program completion criterion (the boundary condition)

The program has **no self-imposed deadlines, budgets, or timelines.** None is treated as a
constraint on the work, and none should be invented later to force a stopping point.

The only discipline is **falsifiability**. Once an experiment is posed, its hypothesis
must be testable, and its border condition is simply **when that test can be run** — there
is no other gate. An experiment is never "late" or "over budget"; it is either runnable or
not-yet-runnable, and the work is to make it runnable.

The program's **completion criterion is not temporal.** It ends when the accumulated
findings are sufficient to produce a **first functional model worth sharing** — a model
whose behavior earns being put in front of others. Whether that release is open or closed
source is **undecided and deferred**: it is not a criterion, and settling it now would be
premature.

This is the macro version of the per-experiment falsifiability discipline already in
`PREREGISTRATION.md`. There, each hypothesis is bounded by whether it can be tested; here,
the whole program is bounded by whether it has yet produced something worth sharing.
Ambition sets the direction — and the height of that "worth sharing" bar — held
explicitly as **program-level direction, not as an empirical claim.** That separation is
the entire reason this drawer exists.

---

## 2026-07-03 — What motivates the agent to move (policy / objective / teleology)

*(Nested under the completion-criterion framing above: this is a direction the program
faces, not a v0.1 claim.)*

An open question the program will eventually have to answer — and one worth keeping clean
now, before it gets muddled: **what motivates the agent to move?** Three levels, kept
distinct on purpose.

**1. Policy — *how* it moves.** Currently a **random walk**: an unbiased trajectory
generator chosen for even coverage of the world. It is correct and sufficient for v0.1,
and it is deliberately **not motivation** — it has no preference about where to go. It is
the mechanism, not the reason.

**2. Objective — *why toward something*.** The interesting level. Motivation could emerge
**endogenously from prediction error** — curiosity / novelty-seeking / active learning —
once the predictor exists, derived from the agent's **own perceptual dynamics** rather
than imposed as an external symbolic goal. The image is an **amoeba following a
gradient**: not desire, a **gradient of perceptual surprise**. The agent moves toward
where its own predictions fail, because that is where there is something to learn.

**3. Teleology — *why want anything at all*.** The epistemically dangerous level, marked
as such. A curiosity gradient is **a term in an objective function, not a desire.** The
same discipline that keeps "alive" and "conscious" out of the claims applies here:
**functional** motivation (minimize predictive error, maximize information) is defensible
and measurable; **phenomenological** motivation (wanting, desiring, caring) is not, and
must never be smuggled in under the same word. "The agent seeks novelty" is shorthand for
an argmin; it is never a statement that the agent *wants* anything.

**Methodological consequence (matters even in v0.1).** The **policy affects what gets
measured.** A random walk samples the world roughly uniformly; a curiosity-driven agent
would **preferentially sample the border / near-object region** — exactly where prediction
fails most — which changes the **observation distribution the tail metrics run over.** So
any result obtained under a motivated policy must be **reported conditioned on the
policy**: it becomes a property of the **agent–world interaction**, not of the world
alone. This is precisely why the random walk is the correct **unbiased baseline** now — it
is the reference against which any future motivation's effect can be measured. Swap the
policy silently and the tail metrics move for reasons that have nothing to do with the
geometry.

**Connection to grounding (not peripheral).** A **closed action–perception loop** — where
motivation shapes perception and perception shapes action — is close to the definition of
**embodied / situated grounding** (the situated-cognition / grounded-cognition line, e.g.
Barsalou, that the program already leans toward). Motivation is the piece that turns a
**passive perceiver into a situated agent**: the world stops being a dataset the agent is
shown and becomes one it *acts within*.

**Placement.** Likely a **v0.3 / v0.4** direction — when the world gains its own dynamics
(**v0.3**, per the current roadmap) and, later, a second agent (**v0.4**). By then the
**predictor already exists**, so its prediction-error signal is already on hand: a
curiosity objective needs **no new machinery**, only the closing of the loop — feeding the
predictor's own error back in as the drive for the next action. Until then, the random
walk stands, on purpose.

---

## 2026-07-06 — Two kinds of emergence (and why the instinct discipline earns the claim)

*(Conceptual framing, not a v0.1 result: this names a distinction the program is built
around and points at the one design constraint that follows from it — the locality law in
`INSTINCT.md`.)*

The word "emergence" is doing two different jobs in this program, and conflating them would
muddy both. Kept distinct:

**1. Emergence from rules.** Fixed, hard-coded local rules that — *when many agents
interact* — produce collective complexity **no individual contains**. The canonical case is
the **starling murmuration**. Reynolds' **boids** (1987) reproduce it from three purely
local rules — **separation, alignment, cohesion** — with no leader and no global
choreographer. The empirical work on *real* flocks sharpens the point: **Ballerini,
Cavagna, Giardina et al.** (the STARFLAG studies) found each bird attends to a **fixed
small number of nearest neighbors (~6–7)** — a *topological*, not metric, interaction —
again with **no leader and no global plan**. The "dance" exists **only in the interaction**,
never in any bird's head. **No learning is involved**: the complexity comes entirely from
many agents following fixed local rules.

**2. Emergence from learning.** Behavioral or perceptual structure that appears because the
agent **learns from its own prediction error** — **self/world individuation, grounding,
tuned ego-motion subtraction**. This is **ontogeny**, not rule-interaction: the structure
is built in *one* agent over its experience, not summoned from *many* agents interacting.
**This is the heart of H1** (see `PREREGISTRATION.md`).

**The architecture keeps these two apart, and that separation is a strength.** `instinct.py`
is the substrate of **rule-emergence** (fixed local rules); the **learned world model** is
the substrate of **learning-emergence** (structure from prediction error). Because they are
physically separate, neither can be mistaken for the other, and each can be reasoned about
on its own terms.

**The long-horizon territory unique to this program is their *interaction*.** Not
rule-emergence alone, and not learning-emergence alone, but **collective emergence over
agents that individually learn to distinguish self from world** — murmuration-type
dynamics among agents each of which has *learned* an ego-model. **Neither neighbor occupies
this ground**: pure rule-emergence work (Reynolds, and the flocking literature) has **no
learning**; planning world-models (**DINO-WM**, see `FRAMING.md`) have **no emergent
collective**. The intersection is the open direction.

---

## 2026-07-07 — Why measure predictive skill at all (inspiration for PSS)

*(Motivation, not a claim. Points at the origin of the metric; the metric itself and its
scoping limit live in `PREREGISTRATION.md` §6.5.)*

The **Predictive Skill Score** (`PREREGISTRATION.md` §6.5) is inspired by the
**predictive-processing / active-inference** framing — the picture of a perceiver as a
system that predicts its own next input and is driven by where those predictions fail (the
same amoeba-following-a-gradient image as the agent-motivation entry above). That framing
is held here as **direction only**. In the paper, PSS is a **modest operational metric**
(*does the model beat copy-last, and does that depend on its own action?*): compatible with,
but **not evidence for**, active inference's strong free-energy claims — the discipline is
fixed in `PREREGISTRATION.md` §6.5.7, so the inspiration never leaks into a claim.

**Why the "explicit, minimal instinct" discipline earns the right to claim emergence.** A
murmuration is *demonstrably* emergent for one reason only: the rules are **explicit,
minimal, and none of them mentions the global shape**. That is what lets anyone confirm the
flock's form was *not* written into any bird. If the rules were **buried or mixed together**,
a skeptic could fairly say the pattern had been **programmed in unnoticed** — and would be
right to withhold the word "emergent." So the **anti-self-deception discipline is not
housekeeping; it is what licenses the emergence claim itself.**

**What follows — the one binding constraint.** For future collective emergence to be
*possible at all*, every instinct rule must be **local by construction**. That is stated as
**binding design law in `INSTINCT.md`** (the inclusion test, Gate 2): a rule may depend only
on the agent's own state and its immediate perceptual neighborhood, never on global world
state. This document holds the **reason**; `INSTINCT.md` holds the **operational rule**.
The constraint is imposed even in v0.1 — where a single agent makes it invisible — precisely
because it is cheap now and impossible to retrofit once global assumptions have crept in.

---

## 2026-07-11 — Reading the substrate diagnostic without fooling ourselves (a pre-committed rule)

*(Reading discipline for an **exploratory** check — not a claim, not a result, and
explicitly **not** a `PREREGISTRATION.md` amendment. It governs how we read the substrate
tail diagnostic, which is a health check, never the H1 test.)*

A point tail statistic once misled us: a `p99` of **49.61** in the `near_object × rotation`
cell turned out to be an **n=3 outlier** — the near_object regime was so rarely sampled that
its "tail" was a single lucky pose. Stratified sampling (`diagnostics.sample_base_poses_stratified`)
now fills that regime with power, but power alone does not stop a fragile number from being
read as a finding. So, in the same Odysseus-at-the-mast spirit as `PREREGISTRATION.md`'s
standing commitment, the **robustness criterion is committed in advance, in code**
(`diagnostics.decision_rule_criteria`), and evaluated **mechanically** from the data
(`diagnostics.evaluate_decision_rule`) — before the full run's numbers are interpreted.

**The rule.** `near_object × rotation` counts as a *robust candidate signal* iff **all three**
hold (defaults, set before the run):
1. **Effect size** — its `p99` exceeds `interior × rotation` `p99` by a factor **≥ 1.5**.
2. **Separation** — the bootstrap `p99` **CIs of near_object and interior do not overlap**.
3. **Consistency** — the ordering `near_object p99 > interior p99` holds in **each seed
   separately**, not only pooled.

If all three hold → robust candidate signal; the next step is to **explain** it (e.g. a
resolution-control experiment), never to reformulate H1 from this run. If any fails → **not
robust**; the pattern was small-sample structure and is documented as a null/weak result
honestly. If a condition cannot be evaluated (an empty/too-few bin) → **inconclusive**.

**Why here and not in `PREREGISTRATION.md`.** This rule reads an *exploratory* substrate
health check; it sets no H1 threshold and moves nothing frozen. It lives in code (the result
JSON carries both the criteria and the evaluated verdict) and is recorded here as *direction*
— the discipline of deciding what a number will mean before seeing it — exactly the counter
to the "once data is seen, the mind finds a way" failure that `PREREGISTRATION.md` §0 names.
The H1 thresholds remain untouched and unset by this exploratory check.

---

## 2026-07-11 — Blinding the near_object×rotation signal against a sampling artifact (resolution control)

*(Confirmatory follow-up to the entry above, same discipline: a pre-committed rule for an
**exploratory** substrate check, **not** a `PREREGISTRATION.md` amendment.)*

The full stratified run established — pre-committed and robust — that `near_object × rotation`
tail sensitivity exceeds interior by **3.17×** (input_image, CI [2.52, 4.13]) and specifically
**not** near_wall, so it is object-specific rather than generic proximity. Before building the
predictor on top of it, we blind it against one reviewer objection: **is the effect real
encoder geometry, or an artifact of 64 rays sampling a localized object coarsely?**

**Design (the load-bearing control).** Build the near_object base pose set **once** (stratified,
`min_per_regime=50`, seeds 0–2), then measure DINOv2 sensitivity over **those same exact poses**
— identical coordinates and headings — under three sensor configs. near_object is rare (~8% of
space), so non-identical pose sets would give non-comparable near_object samples; the pose set
and its regime **labels are fixed from the reference sensor and never recomputed per condition**
(`diagnostics.build_stratified_pose_set` + the `base_poses` injection into
`run_tail_sensitivity_diagnostic`). The three conditions:

- **100°/64 rays** — current config (~1.56°/ray).
- **180°/64 rays** — wider FOV, coarser (~2.81°/ray): changes *both* FOV and resolution.
- **180°/115 rays** — wider FOV, angular resolution **matched** to 100°/64 (~1.56°/ray):
  isolates FOV while holding resolution. The 180°/64-vs-180°/115 contrast isolates resolution
  from FOV.

**The rule** (`diagnostics.resolution_control_criteria`, evaluated by
`evaluate_resolution_control`; threshold set before the run):
- **Survives** (real geometry) iff, in the resolution-matched **180°/115** condition, the
  `near_object/interior` p99 ratio (rotation, input_image) is **≥ 2.0** *and* its bootstrap CI
  **excludes 1.0**. Predicted signature: the ratio stays comparable to 100°/64.
- **Collapses** (angular-sampling artifact) iff that ratio falls below 2.0 or its CI overlaps
  1.0 — the signature would be a sharp drop *specifically* in the resolution-matched condition.
- **Inconclusive** iff the decisive ratio/CI cannot be evaluated (empty bin).

Same posture as always: this **confirms or refutes** an established exploratory signal before
we invest in the predictor; it is not a preregistration claim, touches nothing frozen, and does
not reformulate H1.

---

## 2026-07-11 — Center of gravity: interpretive capacity, not world-modeling as an end (and a deferred rename)

*(Directional framing for the whole program — **not** an empirical claim, not a result, and it
supersedes nothing already frozen. Additive north-star only. It cross-references `FRAMING.md`'s
ethological / Umwelt material and world-model-frontier positioning rather than restating them.)*

**The program's center of gravity is the agent's interpretive and adaptive capacities, not
world-modeling as an end in itself.** The effort is to endow the seed with the machinery it
needs to interpret a world it does **not** control — one that may be chaotic, arbitrary,
indifferent, or hostile. This must be stated precisely, because the opposite reading is easy to
fall into and wrong: **it does not minimize, simplify, or make tractable the world the agent
operates in.** The world stays full and demanding, and its being possibly chaotic *is* the
point. What shifts is only *where the design effort goes* — **not into engineering a friendly
world that makes interpretation easy, but into giving the agent the capacities by which any
world, however arbitrary, becomes interpretable to it.** The world is the challenge the seed is
tested against, never something reduced to meet the seed halfway.

**World-modeling is subordinate to adaptation — subordinate, not discarded.** The agent still
builds a model of its world: individuating self from world, drawing the Umwelt boundary (von
Uexküll; `FRAMING.md`), is itself a form of world-modeling. But that modeling is a **means to
adaptive interpretation, not the end** — the world model exists **only insofar as the agent
needs it to interpret and adapt**, no more of it than adaptation requires. This is the real
difference from the reconstructive / planning world-model tradition (LeCun's line; DINO-WM —
`FRAMING.md`), where **fidelity** of the world model sits closer to the goal. Two misreadings,
both explicitly rejected:

1. **That the world is minimized.** It is not — it may be chaotic, and its being chaotic is the
   test, not a defect to be sanded down.
2. **That world-modeling is dispensable.** It is not — the agent must individuate self from
   world to interpret anything at all; without that boundary there is nothing to adapt *to*.

This adjoins, and does not replace, `FRAMING.md`'s standing guidance to *anchor the contribution
in the grounding question, not the encoder choice*: the same instinct one level up — the
contribution is the seed's capacity to interpret and adapt, and the world model is machinery in
service of that.

**A possible future rename, deferred by discipline.** The current name **"Seed World Model"**
puts its weight on *"World Model,"* which — by the emphasis above — undersells the actual focus:
the **seed's** interpretive and adaptive capacity. (The *"Seed"* half is exactly right and stays;
it is the phylogeny/ontogeny thesis of `FRAMING.md`, "the thesis in two words.") A rename to
**"Seed Model"** is therefore under consideration — and **deliberately deferred** until the
system is operational and the agent's behavior against arbitrary worlds can actually be
**observed**. The name must follow the evidence, not precede it: only once an operational agent
shows *how* it interprets and adapts to chaotic worlds will the honest name be clear. Renaming
now would pay real cost — broken links, arXiv priority-date continuity, the Lexical Consensus
paper chain, `simbionte.org/swm`, the preregistration's identity — for a benefit that **cannot
yet be evaluated**, because the behavior that would justify "Seed Model" has not been observed
(no predictor yet, no agent-facing-a-world yet). Recorded here as a **committed direction to
revisit at operational maturity**, with the reasoning preserved so the future decision arrives
with its thinking already done.

---

## 2026-07-14 — Pre-freeze confirmatory infrastructure committed (not a freeze)

*(Record of a concrete pre-freeze step, not a claim and not a result. It resolves the last
infrastructure blocker that stood between the aligned preregistration and a later,
human-approved freeze; it changes nothing frozen and interprets no predictor output.)*

The confirmatory predictor needs held-apart worlds and a coverage-guaranteed evaluation
before it can be trained and read honestly. That infrastructure now exists, deterministically
and committed, with **no predictor built and no result inspected**:

- a **40-layout** confirmatory scene bank (`layout_000`…`layout_039`), generated from fixed
  seeds, split **28 train / 6 validation / 6 test** — the integer realization of the
  registered 70/15/15 layout design (6 ≥ 5 test layouts). `DEMO_SCENE` is **excluded** from
  every confirmatory split and stays debug/demo/substrate-diagnostic only. Persisted as
  `layout_manifest.json` with a content SHA-256;
- a pre-committed **six-bin** semantic discretization of the continuous `(turn, forward)`
  action (fixed boundaries from the implemented ±20° / [0.2,0.6] support, never empirical
  quantiles);
- a separate **action-balanced evaluation-transition** generator that guarantees 50 valid
  transitions per (geometric regime × action bin) cell for every validation/test layout
  (900 per layout), persisted as `evaluation_transition_manifest.json` with a content SHA-256.

Random-walk **training** experience stays separate from this stratified confirmatory
**evaluation**; only the action-balanced estimate determines the registered H1 verdict. This
is a *pre-freeze* step: `PREREGISTRATION.md` remains **NOT YET FROZEN**, and the freeze
remains a later, minimal, human-approved commit (the discipline of `PREREGISTRATION.md` §0/§12,
unchanged here).

---

## 2026-07-18 — What determines the H1 verdict (reading discipline; not a preregistration change)

*(Reading discipline agreed **after** seeing validation output — a rule about how the already-
frozen endpoint is read, **not** a modification of any frozen text. It sets no threshold, moves
nothing in `PREREGISTRATION.md`, and does not reinterpret any observed number.)*

The **preregistered, action-balanced regime PSS contrasts** (`PREREGISTRATION.md` §9.10–§9.11,
decision table §11) are the **sole** determinant of the primary H1 verdict:

```
PSS_interior > PSS_near_surface > PSS_border_occlusion
```

with the frozen adjacent-effect (≥ 0.05), CI (`hierarchical_bootstrap_95_CI_lower > 0`), and
4/5-seed consistency requirements. Nothing else can raise, lower, substitute for, or soften that
verdict.

In particular, two readings that are tempting once the numbers are in front of us are **explicitly
exploratory context only** and **cannot alter or replace** the primary verdict:

1. **Absolute regime error** (`E_model` / cosine error per regime, in raw units). Whether one
   regime's absolute error looks large or small is descriptive. The registered endpoint is the
   **PSS ordering and its adjacent contrasts**, not absolute error levels.
2. **The difficulty / action-utility dissociation** — any observation that predictive *difficulty*
   ordering and action-conditioning *utility* come apart across regimes. Interesting, worth a
   future pre-registration, but it is **not** the registered contrast and does not enter the §11
   decision table.

This discipline is symmetric and pre-committed in the §0 spirit: it binds **regardless of which way
the observed PSS contrasts fall**. If the registered contrasts reverse or go flat, the verdict is
`h1_not_supported` / `h1_partially_supported` per §11 exactly as written — an exploratory absolute-
error or dissociation reading may **not** be used to rescue, reinterpret, or downgrade that outcome.
Exploratory findings may motivate the next pre-registration (`PREREGISTRATION.md` §13); they never
count as confirmation, refutation, or substitution of H1.

**Scope note (paired with the training-admissibility fix of the same date).** A separate correction
this day fixed the adequate-training plateau rule (`is_plateaued`) to use the frozen best-so-far
early-stopping baseline (`PREREGISTRATION.md` §9.9). That fix concerns **training admissibility only**
— whether a run reaches `run_status = ok` versus `inconclusive / inadequate_training`. It does **not**
touch the H1 endpoint, and it does not reinterpret the observed regime PSS. The primary H1 verdict
remains determined **exclusively** by the frozen PSS contrasts above.
