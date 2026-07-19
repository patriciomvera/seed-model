# V0.1 — Closing Document (Internal Learnings)

**Date:** 2026-07-19
**Status:** v0.1 substrate + predictor phase **closed**. Test split opened once and is not
reopened.
**Purpose:** Internal learnings only. This is **not** a paper, **not** a results report for
publication. It records what v0.1 established, where it went wrong, what we learned, and how
those learnings shape v0.2. It changes nothing frozen: `PREREGISTRATION.md`, its verdict, and
all run artifacts stand as they were emitted.

Cross-references: [PREREGISTRATION.md](PREREGISTRATION.md) (the frozen spine),
[PROTOCOL.md](PROTOCOL.md) (north-star direction), [FRAMING.md](FRAMING.md) (positioning).

---

## 1. What v0.1 established (admissible, on the blind test)

The seed predicts the perceptual consequences of its own action and generalizes to unseen
layouts. On the locked test split, evaluated once, mechanically:

- **Global predictive skill:** test **PSS 0.61** (validation 0.63; generalization gap 0.02).
  The predictor reduces held-out copy-last error by well over the 10% floor, and validation→test
  skill is essentially flat — it did not memorize the training layouts.
- **Action conditioning:** **ADI 0.63**; action-shuffle degrades prediction by **2.71×**; the
  no-action ablation falls **below the gate**. Correct knowledge of the agent's own action is
  materially load-bearing, not decorative.
- **Admissibility:** all **seven** admissibility gates passed (frozen encoder, layout integrity,
  regime-definition integrity, action×regime coverage, E_copy dynamic range, global predictor
  skill, action dependence, adequate training, generalization — the gate set of
  `PREREGISTRATION.md` §11). One pass on the locked test split; the verdict is the mechanical
  output of the frozen decision table.
- **Encoder integrity:** the committed encoder `param_sha256` is **bit-identical** to the
  training encoder — the perceptual geometry received no gradients and did not drift between
  training and test.

In the terms of the program: the **self** half of individuation works. Under a fixed, partial,
morphology-specific sensor, a small agent learns which part of its perceptual change is caused
by its own movement, and that skill transfers to layouts it never trained on.

## 2. The H1 verdict, stated precisely

Mechanical verdict on test: **`h1_partially_supported`**.

The registered ordering is `PSS_interior > PSS_near_surface > PSS_border_occlusion`, with two
adjacent contrasts, each requiring a ≥0.05 gap, a hierarchical-bootstrap 95% CI excluding zero
in the registered direction, and the full ordering holding in ≥4/5 seeds. As the frozen decision
table emitted it:

- **`near_surface` > `border` qualifies:** gap **+0.30**, CI excludes the threshold.
- **`interior` > `near_surface` reverses:** gap **−0.25**, and it reverses in **all 5 seeds**.
- **Full registered ordering holds in 0/5 seeds.**

Exactly one of the two adjacent contrasts qualifies, which is precisely the definition of
`h1_partially_supported` (§11). This is reported as the table emitted it — not softened, not
inflated. One contrast is in the predicted direction with a clean interval; the other is a
consistent reversal.

## 3. The central finding — the difficulty / action-utility dissociation

This is the scientific payload of v0.1.

**PSS measures how much knowing your own action beats copy-last — not how hard prediction is in
absolute terms.** The two are not the same thing, because the copy-last baseline `E_copy` itself
stratifies by regime. PSS is a ratio against a denominator that is not constant across regimes,
so it reports *relative advantage*, not *absolute difficulty*.

When the two axes are read separately, they come apart cleanly:

- **Absolute prediction error** (`E_model`, raw units) follows the geometric gradient H1
  predicted: **interior < near-surface < border**. The world *is* hardest to predict at borders
  and occlusions, exactly as the geometric-continuity intuition says.
- **PSS does not follow that gradient** — and its `interior > near_surface` step reverses —
  because near-surface is **where knowing the action helps most**, not where the world is
  hardest. In the open interior, copy-last is already a strong baseline (little changes per
  step), so there is less headroom for action-knowledge to add skill; near a surface, the same
  action produces large, action-legible perceptual change, so action-conditioning wins by more.

**Frame this correctly.** PSS was not "wrong." It is a well-defined metric measuring
action-utility, and it measured it faithfully. The issue is one of **operationalization**: H1
was written with PSS as the dependent variable, while the hypothesis conceptually pointed at
**predictive difficulty** — and in this world those two quantities dissociate. The reversal in
the registered contrast is not noise and not a bug; it is the signature of that dissociation.

The dissociation is a **genuine finding**, not an error. It is also explicitly exploratory under
the frozen reading discipline (`PROTOCOL.md`, 2026-07-18): it cannot rescue, reinterpret, or
downgrade the §11 verdict, and it does not. It stands as the thing v0.1 actually taught us, and
it is what v0.2 is designed around.

## 4. Where we went wrong — the `near_object × rotation` detour

The most instructive failure of the substrate phase, recorded honestly.

For roughly **three weeks** we pursued an apparent robust, object-specific rotation-sensitivity
signal in the substrate: the encoder seemed to respond discontinuously to small rotations
specifically when a near object was in view. The trajectory of that pursuit:

1. **A point statistic misled us early.** A `p99` of **49.61** in the `near_object × rotation`
   cell looked like a strong tail effect. It was **n=3** — the near_object regime was so rarely
   sampled by uniform poses that its "tail" was a single lucky pose.
2. **Stratified sampling seemed to confirm it.** Filling the regime with power
   (`sample_base_poses_stratified`) moderated the effect to a pre-committed, CI-backed **~3×**
   over interior, object-specific and not near-wall. Under the committed decision rule this read
   as a *robust candidate signal* — which, per the discipline, obligated us to **explain** it,
   not to build H1 on it.
3. **The pre-committed factorial re-diagnostic resolved it.** The resolution×FOV factorial —
   measuring the identical fixed pose set under 100°/64, 180°/64, and resolution-matched
   180°/115 — returned the verdict **`fov_specific`**. The effect is **real**, but it is tied to
   the **100° sensor morphology** (an angular-sampling interaction of the sensor–render–encoder
   pipeline), **not** a universal property of the encoder. It survived angular refinement at
   100° and did not generalize to wider FOVs.

**The discipline that caught it,** and would have caught it regardless of which way we hoped it
fell:

- **pre-committed decision rules** written in code before the numbers were read
  (`decision_rule_criteria`, `resolution_control_criteria`), evaluated mechanically;
- **CIs, never point estimates,** as the unit of evidence — the n=3 outlier dies the moment an
  interval is required;
- **the stub as a negative control** and **identical-pose anti-confounds** (the pose set and its
  regime labels fixed from the reference sensor, never recomputed per condition), so the
  cross-FOV contrast compared like with like;
- **refusing to build the predictor on an unvalidated substrate signal** — the confirmatory
  separation that kept `near_object × rotation` labeled exploratory (C7) and out of the predictor
  architecture and training.

This is the clearest example in v0.1 of the **establish-before-explain** discipline paying off.
Had we skipped the factorial and taken the stratified ~3× at face value, we would have built the
predictor on an **artifact of the sensor morphology** and mistaken it for encoder geometry. The
three weeks were not wasted; they are what the discipline costs, and what it bought was not
building on sand.

## 5. What this means for v0.2 (concrete design implications)

1. **Separate the two axes v0.1 collapsed.** v0.1 wrote one hypothesis over a metric that
   conflates *absolute predictive difficulty* (geometric — where the world is hard) with
   *action-information-utility* (PSS-like — where the agent's own action matters most). v0.1
   proved these are distinct. v0.2 needs metrics that measure each on its own axis and report
   them separately; a single ratio metric will hide the dissociation again.

2. **Give the metric dynamic range where it matters.** The random-walk process generates many
   perceptually near-trivial transitions — the `E_copy` floor is hit at ~0 for a large share of
   steps, and the no-action ablation sits near the gate. When most transitions barely change the
   view, the metric spends its range on cases where nothing is at stake. v0.2's sampling and/or
   task should **reduce trivial transitions** so the measurement lives where prediction is
   actually informative.

3. **Introduce the moving world — the "world" half of individuation.** v0.2 breaks the
   static-world assumption: perceptual change is **no longer all self-caused**. For the first
   time a residual appears that the agent's own action **cannot** explain — the functional birth
   of the self/world boundary. The difficulty/action-utility dissociation sharpens exactly what
   to measure there: the residual left after action-conditioning is the signal of non-self
   change, and it must be distinguished from the merely-hard-to-predict self-caused change that
   v0.1 showed also exists.

4. **Treat sensor morphology as Umwelt, not defect.** The `fov_specific` finding says the
   `near_object × rotation` structure is a property of the agent's 100° window, not a flaw in the
   encoder. Consistent with the von Uexküll framing (`FRAMING.md`), v0.2 should treat
   morphology-specific structure as a **property to characterize**, not an artifact to clean away.
   The agent's world is what its sensor makes available; that structure is part of the object of
   study.

## 6. Discipline that held (brief)

- **Pre-registration frozen before data.** H1, thresholds, gates, and the decision table were
  fixed (2026-07-14 freeze) before any predictor result existed.
- **Decision rules evaluated mechanically.** The verdict is the output of the frozen table, not
  a judgment call made after seeing the numbers.
- **The plateau bug was certified via counterfactual.** The adequate-training fix
  (best-so-far early-stopping baseline, §9.9) was one we would apply **regardless of which way it
  moved the result** — it concerns training admissibility only and does not touch the H1
  endpoint. It was fixed on that basis, not because of its effect on the verdict.
- **Test opened once, blind, with a bit-identical encoder.** One locked evaluation, under the
  explicit frozen-preregistration command and human review, with the encoder `param_sha256`
  verified identical to training.
- **Reported as emitted.** The verdict is stated as the frozen table produced it —
  `h1_partially_supported`, one contrast qualifying and one reversing — not as we hoped it would
  read.

---

*v0.1 established the self side and closed it honestly: the seed predicts its own action's
perceptual consequences and generalizes; H1 is partially supported; and the difficulty /
action-utility dissociation is the learning that shapes v0.2. The moving world is next.*
