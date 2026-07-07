# BENCHMARKS — External Calibration Roadmap

**Status:** Roadmap for *external* benchmarks. **Not** an empirical claim, **not** a
result, and **not** a definition of success. A benchmark here is **external calibration**:
a way to see how the forward-model machinery behaves on a task *others* also run, without
redefining the primary hypothesis or displacing the program's focus on self/world
individuation and grounding.

> **A benchmark result can show the machinery works on a recognizable external task. It does
> not, by itself, confirm H1.** H1 is confirmed only by the registered analysis in
> `PREREGISTRATION.md` (the PSS family, the falsification gates, the H1 geometric-continuity
> gradient). A strong Two-Room number is calibration, not the claim.

**Where this sits.** `PREREGISTRATION.md` is the falsifiable spine and the sole definition
of success. `PROBES.md` holds internal diagnostics. **This document holds external
benchmarks** — the least load-bearing of the three: it exists to make the machinery legible
to outsiders and to catch gross failures, never to carry the argument.

---

## 2026-07-07 — Why an external benchmark at all (and its ceiling)

The program's contribution is a *scientific question* (does inherited geometry bound
prediction?), not a leaderboard entry (`FRAMING.md`). But a purely bespoke setup is hard for
others to calibrate against. A recognizable external task answers a narrow, honest question:
**does the forward-model machinery behave sensibly on a task the field already understands?**

What a benchmark **can** do: show the loop trains, predicts, beats its baselines, and fails
where it should. What a benchmark **cannot** do: stand in for the registered H1 analysis,
establish the geometry claim, or license any individuation/grounding language. Keep the two
firmly separate — the benchmark is instrumentation, the preregistration is the experiment.

---

## 2026-07-07 — B01: Two-Room Predictive Navigation

A single agent in a **two-room world joined by a doorway**. The doorway makes occlusion
borders first-class (a whole room appears/disappears through it), which is why the task is a
natural external mirror of v0.1's geometric concerns without being built to flatter them.

### Constraint-preservation list (binding for every B01 level)

Any B01 level must preserve the program's invariants — a benchmark may not smuggle in
capabilities v0.1 forbids:

- **Local perception only.** First-person view; no god's-eye state fed to the agent (same
  locality discipline as `INSTINCT.md` Gate 2).
- **Action-conditioned prediction.** The claim under test stays `current latent + action →
  next latent`.
- **Held-out evaluation** at the layout/trajectory unit; no near-duplicate transitions
  straddling train/test (same discipline as `PREREGISTRATION.md` §7).
- **Explicit baselines.** Every number is reported against copy-last and action-shuffle
  (below), never in isolation.
- **No hidden global state.** No variable the embodied agent could not itself sense.
- **No planning claim** unless the level is explicitly marked **future** (B01-C/D).

### Metric vocabulary — reuse `PREREGISTRATION.md` §6.5, do not reinvent

B01 reports the **already-registered** metrics. It introduces **no parallel metric names**;
each cross-references its definition:

- **PSS vs copy-last** — Predictive Skill Score `= 1 − E_model/E_copy` against the
  persistence baseline (`PREREGISTRATION.md` §6.5.3).
- **ADI vs action-shuffle** — action-dependence `= PSS − PSS_action-shuffle`
  (`PREREGISTRATION.md` §6.5.5).
- **Held-out error** at the correct split unit (`PREREGISTRATION.md` §7).
- **E_copy floor** applies (`PREREGISTRATION.md` §6.5.4): report PSS only where the world
  changes enough for it to be meaningful.

### The four levels

| Level | What it adds | Scope | Planning? |
|---|---|---|---|
| **B01-A** | one-step latent prediction | **near v0.1** | no |
| **B01-B** | doorway / border surprise | **near v0.1** | no |
| **B01-C** | violation-of-expectation | **future** | expectation/control-flavored |
| **B01-D** | goal-conditioned navigation | **future** | **yes — planner (MPC)** |

**B01-A — one-step latent prediction (near v0.1 scope).** The Two-Room analog of v0.1's
forward-model test: predict the next latent given the current latent and action. Reported as
**PSS vs copy-last** and **ADI vs action-shuffle** on **held-out** trajectories (§6.5). This
is the level closest to what v0.1 already does; a healthy B01-A is calibration that the
machinery works on an external map.

**B01-B — doorway / border surprise (near v0.1 scope).** At the doorway an occlusion border
sweeps the view. Compare prediction residual at **border vs interior** views — the *same
border/interior comparison* the H1 geometric stratification makes
(`PREREGISTRATION.md` §6.5.6; H1-border), and the internal companion to the tail-metrics and
P04 regime work. Reuses the stratification vocabulary directly; it does **not** define a new
"doorway metric." A residual elevated at the doorway parallels H1-border **externally** — a
calibration echo of the registered prediction, not a substitute for it.

**B01-C — violation-of-expectation (future extension).** Introduce a scene that violates a
learned regularity and read the model's response. This moves beyond one-step forward
prediction toward expectation/inference machinery and is **explicitly outside the v0.1
forward-model scope** and the program's current individuation/grounding focus. Named now so
it is not mistaken for near-term work.

**B01-D — goal-conditioned navigation (future extension; touches planning).** Navigate to a
specified goal by **planning over latent rollouts** — model-predictive control (**MPC**)
that unrolls the forward model and selects actions. **This is the point that crosses into
planning territory** (action-changes-world / control), which v0.1 deliberately excludes
(README "v0.1 design decisions"). B01-D is an **optional future direction, not a
commitment**: it is recorded so the roadmap is legible, and flagged so no v0.1 result is
ever read as a planning result.

### Scope summary

> **Only B01-A and B01-B are near v0.1 scope.** B01-C and B01-D are **future** and
> **planning-flavored** — outside the v0.1 forward-model scope and outside the program's
> current individuation/grounding focus. B01-D in particular uses a planner (MPC over latent
> rollouts) and marks the boundary where the benchmark would touch planning/control.

---

*This document defines external calibration only. Success is defined solely in
`PREREGISTRATION.md`; a benchmark result never confirms H1 on its own.*
