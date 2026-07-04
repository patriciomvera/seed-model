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
