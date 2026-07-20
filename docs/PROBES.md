# PROBES — Internal Probe Discipline

**Status:** Methodological design law for *internal diagnostics*. **Not** an empirical
claim, **not** a result, and **not** a success criterion. This document governs how the
program reads structure *inside* the model — what is admissible to decode, from where in
the loop, under which controls, and how far the reading may be pushed before it becomes
overreach.

**Where this sits.** `PREREGISTRATION.md` holds the falsifiable claims and defines what
*success* is (the PSS family and the falsification gates, §6.5). `diagnostics.py` holds
the *external* substrate pre-checks (smoothness; the tail-metrics regime stratification).
**This document holds the *internal* diagnostics** — linear-decodability probes on the
model's own states. It is a sibling of `INSTINCT.md` in kind: a standing discipline on
method, settled before the machinery exists so no later reading rests on a shortcut we
quietly took.

**Lineage.** The probe discipline is inherited from the researcher's *Intention Collapse*
methodology and adapted to this program's forward-model setting. The vocabulary (extraction
points, anti-leakage, the interpretation ceiling) is carried over deliberately.

---

## 2026-07-07 — The probe contract

### Principle 0 — Probes are diagnostic, not primary evidence

A probe **explains what internal structure accompanies successful prediction**; it does
**not define success**. Success is defined *only* in `PREREGISTRATION.md`: the Predictive
Skill Score over copy-last, the action-dependence reading (ADI), the falsification gates,
and the H1 geometric-continuity gradient (§6.5). A probe result is never a substitute for
that registered analysis, never a headline, and never — on its own — a confirmation of H1.

> A probe answers "*what does the internal state carry?*", never "*did the model
> succeed?*". If a sentence uses a probe to claim success, it has crossed the line this
> document exists to hold.

### Principle 1 — Explicit extraction points

The model runs a perceive → act → predict → observe → error loop. Every probe **must
declare the exact point** at which it reads the model's state. The five canonical points:

| Point | Where in the loop | State available |
|---|---|---|
| **E0** | pre-action | current latent percept; no action yet applied |
| **E1** | post-action | action has been supplied/applied (action is now *input*) |
| **E2** | post-prediction / pre-observation | predicted next latent formed; true next not yet seen |
| **E3** | post-observation / pre-error | true next latent observed; error not yet computed |
| **E4** | post-error | prediction error computed and (in a learner) available to update |

A probe with no declared extraction point is inadmissible. A probe that reads across points
(e.g. E0 **and** E4) must report each point **separately** — the whole value is in *where*
the structure appears.

### Principle 2 — The anti-leakage rule (load-bearing)

> **A probe may not decode a variable that was supplied to the model as input at (or
> before) the extraction point.**

Decoding a variable the model was *handed* measures the wiring, not internal structure.
The canonical trap: decoding the **action** from a **post-action (E1)** state. In v0.1 the
action is an *externally supplied input* (random-walk policy — see §"v0.1 realities"), so a
post-action action-decode recovers the input by construction. That is **leakage, not
evidence** of an internal decision.

Consequently, **pre-action, post-action, and post-error probes are reported separately**,
never pooled. The same target variable can be admissible at one point and leakage at
another; collapsing the points hides exactly the distinction that makes a probe meaningful.

### Principle 3 — The interpretation ceiling

> **Recoverability = linear decodability. Nothing more.**

A positive probe licenses one sentence and no more: *"variable V is linearly decodable from
state S at point E, above its controls."* It does **not** license:

- **causal use** — that the model *uses* V. Decodability is correlational; **causal claims
  require intervention** (ablate/patch the subspace and show the behavior changes).
- **intention / understanding / goals / consciousness** — none of these follow from
  decodability, ever. The same discipline that keeps "alive," "wants," and "understands"
  out of the empirical claims (`FRAMING.md`, `PROTOCOL.md`) binds here without exception.

State the ceiling in every probe report. A probe that survives all controls is a
*decodability* result; promoting it to a *use* or *cognition* result is the overreach this
principle forbids.

---

## 2026-07-07 — Required controls

No probe result is reportable until it clears **all** applicable controls. These separate a
genuine internal signal from decoder capacity, dataset structure, and leakage.

1. **Label-shuffle.** Refit the decoder on shuffled labels; genuine signal collapses to
   chance. Establishes the chance floor for *this* decoder and dataset.
2. **Time-shuffle (temporal targets).** For any target defined across time (e.g. surprise,
   next-state features), shuffle the temporal pairing; the signal must depend on the true
   temporal order.
3. **Untrained-agent baseline.** Run the identical probe on an untrained / randomly
   initialized model. Structure present *before* learning is architectural or input-driven,
   not learned.
4. **Random-latent / random-hidden-state.** Decode from random vectors of matched shape;
   bounds what the decoder can extract from noise of the same dimensionality.
5. **Held-out evaluation at the correct unit.** Fit and evaluate on a split made at the
   **layout / trajectory** level — the same discipline as `PREREGISTRATION.md` §7. **No
   near-duplicate transitions may straddle train and test.** A probe that "generalizes"
   only because adjacent frames leaked across the split has shown nothing.
6. **Future-leakage check.** Verify the state at extraction point E could not have
   incorporated information from *after* the target's timestamp (no acausal peeking through
   buffering, normalization statistics, or bidirectional context).
7. **Linear-before-nonlinear.** Report the **linear** decoder first and as the headline. A
   nonlinear probe may be added, but only alongside the linear result — because the
   interpretation ceiling is *linear* decodability, a nonlinear-only result overstates what
   is recoverable in the geometry.

A probe that clears 1–7 is a decodability finding. One that skips a control is a figure, not
a finding.

---

## 2026-07-07 — Probe report template

Every probe run is recorded with this template. Blank or as-yet-unset fields are filled
before any interpretation.

```
PROBE ID / name:            e.g. P04 geometry-region
Milestone admissibility:    v0.1 | v0.2 | v0.3 | v0.4 | future
Machinery precondition:     what must exist for this probe to be meaningful
                            (e.g. "requires forward model / predictor")
Extraction point(s):        E0 | E1 | E2 | E3 | E4  (report each separately)
Target variable:            what is decoded
Anti-leakage status:        admissible | LEAKAGE (target was an input at this point)
Decoder:                    linear (headline) [+ nonlinear, secondary]
Eval unit / split:          layout/trajectory-level; no near-duplicate straddling
Controls run:               label-shuffle | time-shuffle | untrained | random-latent |
                            held-out-unit | future-leakage | linear-before-nonlinear
Metric + chance floor:      decodability metric and the label-shuffle floor
Result vs controls:         the margin over every control (this is the finding)
Interpretation ceiling:     "V is linearly decodable from S at E, above controls."
                            NOT causal use, NOT intention/understanding/consciousness.
```

---

## 2026-07-07 — Milestone + machinery preconditions (which probes v0.1 admits)

**Every probe declares BOTH a milestone AND a machinery precondition.** A probe can be
milestone-appropriate yet inadmissible because the machinery it reads does not yet exist
(no predictor, no policy distribution, no non-self change).

**v0.1 realities that gate admissibility:**

- **Random-walk policy** — the action is *externally supplied*, not chosen by a policy
  distribution. Decoding the action is leakage (Principle 2); there is no genuine decision
  or entropy to read.
- **Static world** — *all* change is self-caused. There is no non-self residual to attribute
  a cause to.
- **No predictor yet** — until the forward model lands there is no prediction, no predicted
  latent, and no prediction error to probe.
- **No goals, no planning, no second agent** — nothing in v0.1 carries a goal or another
  agent's state.

### The probe register

| ID | Name | v0.1 status | Machinery precondition | Why |
|---|---|---|---|---|
| **P04** | geometry-region | **PRIMARY (v0.1)** | percept + a state to read | Decodes local geometric regime; the internal analog of the tail-metrics stratification. |
| **P05** | effective dimensionality | **admissible (v0.1), descriptive** | any state | Describes the state manifold; makes no target-variable claim. |
| **P02** | prediction-error / surprise | **admissible once predictor exists** | requires forward model | No predictor in v0.1 ⇒ no surprise to decode yet. |
| **P01** | action | **future** (not v0.1-admissible) | requires a genuine policy distribution | Random-walk action is an input ⇒ decoding it is leakage. |
| **P06** | collapse / entropy | **future** | requires a genuine policy distribution | No policy distribution ⇒ no entropy/collapse to measure. |
| **P03** | residual-cause | **v0.2 / v0.3** (see note) | requires non-self-caused change | Static world ⇒ no non-self residual. |
| **P07** | goal | **future** | requires goals / planning | Lives in planning territory; outside v0.1. |

**P03 note.** Residual-cause requires change the agent did *not* cause — moving objects
(**v0.2**) or a second agent (**v0.3/v0.4**). In v0.1 it is admissible **only** for
**pre-registered artificial-perturbation tests** (a deliberately injected, logged, non-self
change); any other v0.1 use is **exploratory** and labeled as such.

### The minimal v0.1 probe set

> **P04 (primary) · P05 (descriptive) · P02 (once the predictor exists).**

Everything else is future-facing and named here so it cannot be quietly back-dated into a
v0.1 result.

---

## 2026-07-07 — P04, the primary v0.1 probe (geometry-region)

**Question.** Does the model's internal state linearly encode the **local geometric
regime** of the agent's current view?

**Target variable — 3-way, identical to `diagnostics.py`:** `interior` / `near_surface` /
`border`, where `near_surface` is proximity to the nearest *visible* surface (object **or**
wall) and `border` is an object-occlusion silhouette (the same classification
`diagnostics.classify_pose_regime` computes from god's-eye geometry). Using the *same*
regimes is the point: P04 is the **internal-decodability analog of the tail-metrics regime
stratification** — the *same geometric question* H1 asks (interior < near-surface < border),
attacked **internally** (is the regime decodable from the state?) rather than **externally**
(does encoder sensitivity fracture at borders?). The two are complementary readings of one
geometry.

*Optional refinement (not canonical):* `near_surface` may be split into **near-wall** vs
**near-object** — the god's-eye geometry distinguishes them — as a finer-grained variant.
Bands and the wall/object split threshold are the repo-default regime constants adopted
unchanged in PREREGISTRATION.md §7/§9.4 (`near_surface_frac = 0.15`,
`border_depth_ratio = 0.5`, `occlusion_eps = 1e-6`); the canonical P04 target stays the
3-way set to match the external metric one-to-one.

**Anti-circularity (inherited from the tail metrics).** The regime label is computed from
**world geometry only**, never from the state being probed. Defining "border" by where the
state changes and then decoding "border" from the state would be circular; the label and the
decoded-from quantity must be independent, exactly as in `diagnostics.py`.

**Extraction point.** E0 (pre-action) for the current-view regime; E3 (post-observation) for
the realized next-view regime. Reported separately.

**Anti-leakage.** The regime is **not** an input to the model (the agent receives only the
distance-derived latent, never a regime label), so decoding it at E0/E3 is admissible — it
is internal structure, not handed-in wiring.

**Controls.** All of §"Required controls", with the untrained-agent baseline especially
load-bearing: because the frozen encoder already carries geometric structure, a positive
P04 on an *untrained* forward model would show the regime is legible in the **inherited
geometry**, not learned by the dynamics — a distinction P04 must make explicitly.

**Ceiling.** A positive P04 says the regime is *linearly decodable* from the state. It does
**not** say the model *uses* the regime to predict; that is a causal claim requiring
intervention.

---

## 2026-07-07 — P05, effective dimensionality (v0.1, descriptive)

**Question.** How many effective dimensions does the model's state manifold occupy (e.g.
participation ratio / variance spectrum)?

**Status.** Admissible in v0.1 and purely **descriptive** — it characterizes the state
geometry and makes **no target-variable claim**, so the anti-leakage rule does not bind (it
decodes nothing). Reported with the untrained-agent baseline and random-latent control so a
number can be read against "before learning" and "matched noise." Useful as context for
P04 (a collapse in effective dimensionality alongside regime-decodability is worth noting)
but it confirms nothing about H1 on its own.

---

## 2026-07-07 — P02, prediction-error / surprise (admissible once the predictor exists)

**Question.** Is the model's own prediction error (surprise) linearly decodable from its
state — and does it stratify by geometric regime as H1-border predicts?

**Machinery precondition.** *Requires the forward model.* Until the predictor lands there is
no prediction error to read; P02 is registered here so it is ready, not so it can be run
early. Its **time-shuffle** and **future-leakage** controls are essential (surprise is a
temporal target). Once admissible, P02 is the internal companion to the PSS residual
analysis (`PREREGISTRATION.md` §6.5) — but, like every probe, it *accompanies* that analysis
and never replaces it.

---

*This document defines internal diagnostics only. What counts as success — PSS over
copy-last, ADI, the falsification gates, the H1 gradient — lives in `PREREGISTRATION.md` and
is not restated or amended here.*
