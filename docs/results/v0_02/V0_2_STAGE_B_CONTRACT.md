# V0.2 — Stage B Minimal Binocular Predictor Contract

**Status:** Pre-run exploratory implementation contract.

**Date:** 2026-07-27

**Last amended:** 2026-07-27 (§14 — four surgical pre-freeze corrections, applied *before*
the freeze commit and before any training or validation metric existed; they amend §6.2,
§7.3, §7.4, §8.3, and §8.4, and add §0.1)

**Stage boundary:** Stage A established the deterministic perception-to-latent bridge and
emitted `discovery_small_v1`. Stage B adds the smallest learned action-conditioned predictor
that can consume the two ordered eye latents. It does not alter the body, perception,
encoder, policy, layouts, or emitted data.

**Scientific status:** Stage B is a **first-look exploratory run**, not a confirmatory test,
not a morphology-selection experiment, and not the opening of the v0.2 held-out set. Its
purpose is to obtain the first predictor evidence from the already established two-eye
substrate before deciding whether any additional configuration is worth implementing.

---

## 0. Governing principle

> Run the fixed two-eye system once, measure it honestly, and let the result determine what
> question is worth asking next.

This contract deliberately does **not** choose among alternative separations, eye
orientations, FOVs, fusion families, model scales, policies, or layout-bank sizes. Those are
evidence-deferred decisions.

Stage B authorizes one architecture, one discovery split, one training protocol, and the two
conditions already emitted in `discovery_small_v1`:

1. the primary binocular morphology;
2. the duplicated-channel capacity control.

The primary arm is the first two-eye run. The duplicated arm is its already available
capacity baseline, not a morphology search. No other morphology or control is generated or
run.

---

## 0.1 Engineering Stages are not scientific Phases

Two vocabularies run in parallel in v0.2 and **do not map one-to-one**. Neither renumbers the
other, and no existing document is renumbered by this note.

| Vocabulary | What it tracks | Defined by |
|---|---|---|
| **Stages A / B / C** | Engineering and artifact milestones — what has been built, emitted, and hashed | this contract and the Stage A code/manifests |
| **Phases 1 / 2 / 3-D0 / 3-D / 3-C** | Scientific milestones — what has been established, gated, screened, and confirmed | `V0_2_SCOPE.md` |

- **Stage A** built the deterministic perception-to-latent bridge and emitted
  `discovery_small_v1`.
- **Stage B** is the present **exploratory predictor milestone** within the initial v0.2
  characterization. It is the first learned model in v0.2.
- Stage B **does not by itself pass a Phase 2 self-gate**, and it runs **no** Phase 3-D0
  screen, Phase 3-D discovery, or Phase 3-C confirmation. Those require a moving world, a
  frozen `f_self`, a frozen screening rule, and the held-out firewall — none of which Stage B
  touches.
- A completed Stage B therefore licenses **no** statement of the form "Phase 2 passed."

---

## 1. Authority and historical boundary

The scientific and architectural authorities for Stage B are the current `main` versions
of:

- `V0_2_SCOPE.md`;
- `V0_2_BINOCULAR_CONTRACT.md`, including the
  **2026-07-25 control-naming and inferential-scope amendment**;
- the verified manifests and provenance records associated with
  `datasets/discovery_small_v1`;
- the Stage A code and tests that emitted the frozen latent corpus.

The root v0.1 `PREREGISTRATION.md` and `README.md` are historical and frozen. Stage B may
inherit their anti-confound methods—action conditioning, copy-last comparison, layout-level
separation, deterministic seeds, and explicit training adequacy—but it must not import the
obsolete lexical-tier hypothesis, the v0.1 confirmatory thresholds, or the v0.1 verdict
machinery.

The latest audited repository state, at or after documentation commit `10271a6`, governs if
an older local copy of a v0.2 document disagrees with the current repository.

---

## 2. The single Stage B question

Stage B asks:

> Can one fixed, minimal, action-conditioned predictor learn to predict the next ordered
> pair of eye latents from the current ordered pair and the agent's action, on discovery
> layouts not used to fit its weights?

Formally, with frozen per-eye latents:

\[
\mathbf z_t =
(\mathbf z_{L,t},\mathbf z_{R,t}),
\qquad
\mathbf z_{L,t},\mathbf z_{R,t}\in\mathbb R^{384},
\]

and continuous ego-action:

\[
\mathbf a_t=(\mathrm{turn}_t,\mathrm{forward}_t),
\]

the predictor estimates:

\[
\hat{\mathbf z}_{t+1}
=
f_\theta(\mathbf z_{L,t},\mathbf z_{R,t},\mathbf a_t)
=
(\hat{\mathbf z}_{L,t+1},\hat{\mathbf z}_{R,t+1}).
\]

Stage B does not predict whether the primary arm will outperform the duplicated arm. It
measures both under the same protocol.

---

## 3. Frozen data boundary

### 3.1 Authorized corpus

Use only the already emitted `discovery_small_v1` artifacts:

- `3,200` primary-binocular transitions;
- `3,200` duplicated-channel transitions;
- `6,400` transitions total;
- `8` discovery layouts;
- paired poses, actions, layout identities, and sampling times across the two arms.

The authoritative layout manifest registers:

- `12` layouts total;
- `8` discovery layouts;
- `4` held-out layouts;
- verified `layout_manifest_sha256`:

  `51cddac6d6a3f733776856d5b301350530b7782f5307560cd73aa8d699f17067`

The primary morphology manifest remains:

`2746ea7a6f309124a12275f6633e74170973dc4854e6cd53335b09576278a366`

Before implementation, record from the verified artifact metadata:

- exact discovery layout IDs;
- primary and duplicated morphology hashes;
- payload and provenance hashes;
- encoder identity and hash;
- per-arm transition counts;
- the field that establishes cross-arm pairing.

Do not infer any of these from filenames when a verified manifest or header supplies them.

### 3.2 Immutability

Stage B must not:

- regenerate, re-encode, relabel, replace, normalize in place, or rewrite
  `discovery_small_v1`;
- invoke DINOv2 on the corpus again;
- raycast, rasterize, or inspect held-out geometry;
- create new transitions, layouts, sidecars, or morphology manifests;
- change any Stage A transition ID or provenance record.

Any normalization statistics needed by the predictor are computed from the Stage B
**training partition only**, stored in Stage B output artifacts, and never written back into
the corpus.

### 3.3 Held-out firewall

The four registered held-out layouts remain sealed.

Stage B code may read their IDs and partition labels from the verified layout manifest only
to enforce exclusion. It must not load, produce, encode, summarize, or evaluate any held-out
transition data.

There is no Stage B test score.

---

## 4. Authorized conditions

### 4.1 Primary binocular arm

The primary arm is the fixed v0.2 body:

- two laterally separated eyes;
- `interocular_ratio = 0.5`;
- axes at `±30°`;
- `120°` FOV per eye;
- `77` rays per eye;
- ordered, distinct left and right 384-dimensional latents.

### 4.2 Duplicated-channel capacity control

The duplicated arm is the already emitted capacity-matched control:

- `interocular_ratio = 0`;
- axes at `0°`;
- both origins at `p + r·h`;
- two independent coincident raycasts;
- identical left and right strips and latents;
- the same channel count, ordering, per-channel dimension, total input dimension, predictor
  architecture, and downstream parameter count as the primary arm.

The stored legacy identifier `colocated`, if present in immutable artifacts, remains
unchanged and is interpreted canonically as the duplicated-channel capacity control.

### 4.3 Permitted interpretation

Primary versus duplicated is a comparison between:

- the full tested binocular morphology package; and
- a capacity-matched duplicated input.

It bundles five differences:

1. lateral separation and parallax;
2. eye-axis orientation;
3. effective panorama;
4. inter-channel diversity;
5. longitudinal eye-origin position.

It does **not** isolate interocular separation, panorama, disparity, or any other single
mechanism.

### 4.4 Excluded conditions

Stage B does not implement or run:

- one-eye or zeroed-eye ablations;
- the co-located divergent control;
- alternative interocular separations;
- convergent eyes;
- alternative FOVs or ray counts;
- misaligned pairs;
- new policies;
- dynamic objects;
- temporal history, memory, recurrence, or optical flow.

The existing duplicated arm is the only Stage B control because it is already present in
the frozen corpus. No additional configuration follows automatically from this contract.

---

## 5. Discovery-only train/validation split

### 5.1 Unit of separation

The split unit is the complete **layout**, never the transition.

Both morphology arms use exactly the same layout assignment:

- `6` discovery layouts for training;
- `2` discovery layouts for validation;
- `0` held-out layouts.

All transitions belonging to one layout remain in one partition. Cross-arm counterparts
must remain in the same partition.

### 5.2 Deterministic assignment

If no Stage B split manifest already exists, create it before the first predictor training
run as follows:

1. read the eight discovery layout IDs from the verified layout manifest;
2. for each ID, compute lowercase hexadecimal:

   `SHA256("stage_b_discovery_split_v1|" + layout_id)`

3. sort ascending by that digest, breaking an impossible digest tie by ascending
   `layout_id`;
4. assign the first six IDs to `train`;
5. assign the final two IDs to `validation`.

Commit the exact IDs, algorithm label, source layout-manifest hash, and canonical SHA-256 in:

`stage_b_split_manifest.json`

The split is shared by both arms and all training seeds. It may not be changed after any
training or validation metric is inspected.

### 5.3 Scope of the validation result

With two validation layouts, Stage B estimates only exploratory generalization to unseen
discovery layouts. It supports no confirmatory p-value and no claim about the four sealed
held-out layouts.

Do not use transition count as the independent sample size. Always report results per
layout and per training seed before any aggregate.

---

## 6. Minimal predictor and learned-fusion contract

### 6.1 One architecture only

Stage B uses one model family. There is no architecture search, hyperparameter sweep,
ensemble selection, or post-result replacement.

The baseline is the frozen v0.1 `ResidualActionForwardModel`, carried forward mechanically
where possible. Before implementation, inspect its current committed code and config and
record in the Stage B experiment manifest the exact inherited:

- hidden dimensions and depth;
- activation;
- normalization and dropout behavior;
- residual-output convention;
- action preprocessing;
- optimizer;
- learning rate and schedule;
- weight decay;
- batch size;
- gradient clipping;
- checkpoint rule;
- validation cadence;
- maximum training budget;
- plateau/early-stopping rule.

Do not copy these values from an old narrative document when committed executable config is
available.

### 6.2 Only authorized architectural adaptation

The v0.1 model is adapted only to accept and predict the ordered pair:

- current latent width: `384 → 768`;
- predicted residual width: `384 → 768`;
- action width: unchanged;
- hidden topology and all other training choices: inherited unchanged.

Define:

\[
\mathbf z^{LR}_t =
[\mathbf z_{L,t};\mathbf z_{R,t}]
\in\mathbb R^{768}.
\]

The input order is fixed:

\[
[\mathbf z_{L,t};\mathbf z_{R,t};\mathbf a_t].
\]

The network predicts a residual:

\[
\Delta_\theta =
g_\theta([\mathbf z_{L,t};\mathbf z_{R,t};\mathbf a_t]),
\]

\[
\hat{\mathbf z}^{LR}_{t+1}
=
\mathbf z^{LR}_t+\Delta_\theta.
\]

The first learned affine transformation over the ordered concatenation is the Stage B
fusion mechanism. No separate fusion family is compared.

**Residual initialization (amended 2026-07-27, §14.4).** The inherited initialization does
**not** place the residual head near zero. `build_model` calls `torch.manual_seed(seed)` and
then constructs the module with PyTorch's *default* `nn.Linear` initialization, so the final
trunk layer emits a non-negligible \(\Delta\) at step 0. The untrained model therefore does
**not** begin approximately at copy-last, and no such approximation may be assumed when
reading early learning curves. The actual starting point is measured and recorded per run as
the untrained-model error relative to copy-last (§8.4). That number is a **diagnostic only**:
it is not a gate, not an admissibility check, and not a reported Stage B metric.

### 6.3 Fusion prohibitions

Stage B does not add:

- hand-computed disparity;
- explicit interocular distance input;
- absolute pose or heading;
- layout, object, surface, or entity identifiers;
- ray-hit metadata;
- hand-built left-minus-right or correlation channels;
- cross-attention, transformers, recurrence, or memory;
- pretrained or separately supervised fusion.

The model may learn arbitrary relations between the two ordered latents through its ordinary
weights. Nothing in the environment computes those relations for it.

### 6.4 Capacity matching

Train a separate model for each morphology arm. The two models must have:

- identical architecture and parameter count;
- identical optimizer and training budget;
- identical train/validation layout split;
- paired training seeds;
- identical initialization for each same-seed arm pair;
- matched transition order by cross-arm pair identity wherever deterministic batching
  permits.

The morphology condition is not passed as a model input.

---

## 7. Training protocol

### 7.1 Replication

Use exactly three paired training seeds:

`[0, 1, 2]`

This is an exploratory stability check, not a confirmatory replication claim.

For seed `s`, the primary and duplicated models use the same:

- parameter-initialization seed;
- minibatch-order seed;
- validation schedule;
- stopping rule.

No seed is discarded because of its result. A technically invalid run is reported with its
failure reason and may be repeated only with the same seed after a documented
outcome-independent correction.

### 7.2 Training examples

Each example contains only:

- `z_left_t`;
- `z_right_t`;
- continuous `action_t`;
- `z_left_t1`;
- `z_right_t1`;
- provenance needed outside the model path to enforce layout and pairing integrity.

The predictor cannot receive provenance fields.

### 7.3 Optimization target

**Amended 2026-07-27 (§14.2), before freeze.** The executable v0.1 predictor **does** carry an
additional fixed optimization term: `predictor_loss` in
`experiment/seed_world/predictor.py` is `cosine + 0.10 * MSE`, with the weight fixed at
`predictor_config.LOSS_MSE_WEIGHT = 0.10`. Per §6.1 (inherit the executable, not the
narrative) the **complete** composite is inherited rather than silently reduced to cosine.

The Stage B training loss is therefore the equal-eye mean of the complete v0.1 composite:

\[
\mathcal L_{\mathrm{train}}
=
\frac{1}{2}
\sum_{e\in\{L,R\}}
\left[
d_{\cos}(\hat{\mathbf z}_{e,t+1},\mathbf z_{e,t+1})
+
\lambda\,
\mathrm{MSE}(\hat{\mathbf z}_{e,t+1},\mathbf z_{e,t+1})
\right],
\qquad
\lambda = 0.10 .
\]

Left and right contribute equal weight regardless of morphology. The duplicated arm retains
both terms; do not collapse it to one eye during training.

This is one explicit, fully documented loss — not an undocumented composite. There is no loss
comparison: the alternative (cosine-only) loss is not implemented and not run.

**The training loss is deliberately not the reported error.** Executable v0.1 trains on the
composite but selects checkpoints, applies the plateau rule, and reports every error using
**cosine alone**. Stage B preserves that exact distinction (§7.4, §8).

### 7.4 Model selection and stopping

- Evaluate only on the two Stage B validation layouts.
- **Amended 2026-07-27 (§14.2).** Select the checkpoint with the lowest **equal-eye mean
  validation cosine distance** — *not* the §7.3 training loss. This preserves executable
  v0.1, where `train_predictor._val_cosine_error` computes cosine only and both
  `select_checkpoint` and `is_plateaued` consume that cosine history. The MSE term drives
  gradients and nothing else.
- The plateau rule is applied to the same equal-eye mean validation cosine history.
- Apply the inherited v0.1 maximum budget and plateau rule exactly as recorded in the Stage B
  experiment manifest.
- Training metrics cannot select the checkpoint.
- Neither arm may receive a larger budget because its early result appears worse.

If the maximum budget is reached without satisfying the inherited adequate-training rule,
record:

`run_status = optimization_unresolved`

Do not convert that run into a morphological finding.

### 7.5 No tuning loop

After the contract and manifests are frozen, Stage B is one execution. Do not use validation
results to change:

- architecture;
- loss;
- optimizer;
- learning rate;
- batch size;
- seed list;
- split;
- stopping rule;
- inputs or targets.

Any later change is a new, explicitly versioned exploratory stage—not a continuation of
`stage_b_first_look_v1`.

---

## 8. Measurements

All measurements are descriptive and discovery-only.

### 8.1 Model error

For condition \(c\), training seed \(s\), validation layout \(\ell\), and eye
\(e\in\{L,R\}\):

\[
E_{\mathrm{model},e}^{(c,s,\ell)}
=
\operatorname{mean}_t
d_{\cos}
(\hat{\mathbf z}_{e,t+1},\mathbf z_{e,t+1}).
\]

The binocular error is the equal-eye average:

\[
E_{\mathrm{model}}^{(c,s,\ell)}
=
\frac{E_{\mathrm{model},L}^{(c,s,\ell)}
+E_{\mathrm{model},R}^{(c,s,\ell)}}{2}.
\]

### 8.2 Copy-last baseline

\[
E_{\mathrm{copy},e}^{(c,\ell)}
=
\operatorname{mean}_t
d_{\cos}
(\mathbf z_{e,t},\mathbf z_{e,t+1}),
\]

\[
E_{\mathrm{copy}}^{(c,\ell)}
=
\frac{E_{\mathrm{copy},L}^{(c,\ell)}
+E_{\mathrm{copy},R}^{(c,\ell)}}{2}.
\]

Report:

\[
\mathrm{PSS}^{(c,s,\ell)}
=
1-
\frac{E_{\mathrm{model}}^{(c,s,\ell)}}
{E_{\mathrm{copy}}^{(c,\ell)}}.
\]

PSS is read here as action-conditioned skill relative to copy-last, not as an absolute
difficulty measure and not as the Stage B training loss.

If \(E_{\mathrm{copy}}\) is numerically degenerate, report the raw errors and mark PSS
undefined for that unit. Do not stabilize the ratio post hoc with an unregistered constant.

### 8.3 Action-shuffle control

Evaluate each trained checkpoint once with validation actions permuted:

- within condition;
- within validation layout;
- using a deterministic permutation derived from
  `SHA256("stage_b_action_shuffle_v1|" + condition + "|" + seed + "|" + layout_id)`;
- leaving current and target latents paired and unchanged.

Interpret the first 16 hexadecimal characters of that digest as an unsigned 64-bit integer
and use it to initialize NumPy `PCG64`; apply the resulting permutation to the action rows
only. Record the permutation hash. If the permutation is accidentally the identity, rotate
it left by one row and record that deterministic correction.

Report:

\[
E_{\mathrm{shuffle}}^{(c,s,\ell)}
\]

and:

\[
\mathrm{ADI}^{(c,s,\ell)}
=
1-
\frac{E_{\mathrm{model}}^{(c,s,\ell)}}
{E_{\mathrm{shuffle}}^{(c,s,\ell)}}.
\]

**This is the executed v0.1 ADI (confirmed 2026-07-27, §14.1).** `predictor.adi` in
`experiment/seed_world/predictor.py` computes `1 - e_true_action / e_action_shuffle`, and
`train_predictor.evaluate_encoded` calls it as `P.adi(E_model, E_shuf)`. The normalizer is
therefore \(E_{\mathrm{shuffle}}\), **not** \(E_{\mathrm{copy}}\); the alternative
\(\mathrm{PSS}_{\mathrm{true}}-\mathrm{PSS}_{\mathrm{shuffle}}=(E_{\mathrm{shuffle}}-
E_{\mathrm{model}})/E_{\mathrm{copy}}\) is a different quantity and was **not** what produced
the reported v0.1 result. The executed formula and the name `ADI` are preserved unchanged. No
new ADI variant is created, and the two definitions are never mixed.

Action shuffle is a diagnostic of whether the trained predictor uses the registered action.
Stage B sets no confirmatory ADI threshold.

### 8.4 Secondary measurements

Report, without allowing them to replace the cosine reading:

- per-eye latent MSE;
- equal-eye mean MSE;
- training and validation learning curves;
- best-checkpoint step;
- stopping reason;
- parameter count;
- wall-clock time and compute device;
- **the untrained-model diagnostic (added 2026-07-27, §14.4)**: the equal-eye mean validation
  cosine error of the freshly initialized model, alongside \(E_{\mathrm{copy}}\), plus the
  mean magnitude of the initial residual \(\Delta\). Diagnostic only — not a gate, not a
  metric, and never a basis for changing a frozen choice.

### 8.5 Paired arm contrast

Because the arms are paired on layouts, poses, actions, and sampling times, report for every
training seed and validation layout:

\[
\Delta E
=
E_{\mathrm{model}}^{\mathrm{primary}}
-
E_{\mathrm{model}}^{\mathrm{duplicated}},
\]

\[
\Delta \mathrm{PSS}
=
\mathrm{PSS}^{\mathrm{primary}}
-
\mathrm{PSS}^{\mathrm{duplicated}}.
\]

Also report the corresponding raw copy-last errors. A difference in PSS without its
denominator is not interpreted.

Do not attach a causal label such as “parallax effect” to either contrast.

### 8.6 Aggregation discipline

The report must show:

1. each validation layout × training seed result;
2. each seed aggregated with equal layout weight;
3. the overall descriptive mean with equal weight across seeds and layouts;
4. minimum, maximum, and observed range across the six seed-layout units.

Do not:

- report a transition-level p-value;
- treat 800 or more validation transitions as independent replicates;
- apply a confirmatory significance threshold;
- issue a binary “binocular wins” verdict.

---

## 9. Outcome-neutral admissibility checks

A Stage B result is readable only if all of the following pass:

1. **Corpus integrity:** all dataset, payload, provenance, morphology, layout, and encoder
   hashes verify.
2. **Stage A immutability:** no byte under `datasets/discovery_small_v1/` changes.
3. **Discovery-only use:** every loaded transition belongs to one of the eight discovery
   layouts.
4. **Layout separation:** train and validation layout sets are disjoint and exhaust the
   eight discovery layouts.
5. **Held-out exclusion:** no held-out ID appears in a loaded example, output metric, or
   checkpoint-selection record.
6. **Cross-arm pairing:** both arms have the expected one-to-one matched transition
   structure.
7. **Frozen encoder:** Stage B consumes stored latents; no encoder execution or gradient path
   exists.
8. **Model-facing locality:** no pose, layout, entity, hit, or morphology metadata enters
   the predictor.
9. **Capacity match:** primary and duplicated models have identical parameter counts and
   training budgets.
10. **Finite computation:** inputs, losses, gradients, parameters, predictions, and reported
    metrics are finite.
11. **Checkpoint integrity:** selection uses validation loss only and follows the frozen
    stopping rule.
12. **Reproducibility:** rerunning one designated seed reproduces the recorded split, batch
    order, checkpoint step, and metrics within the documented deterministic tolerance.

If an integrity check fails, use:

`stage_b_status = invalid`

and report the exact failed check. An invalid run says nothing about binocular prediction.

If all integrity checks pass but one or more runs end as `optimization_unresolved`, use:

`stage_b_status = complete_with_optimization_limit`

Otherwise use:

`stage_b_status = complete_exploratory`

Neither completion status encodes whether the primary arm performed better.

---

## 10. Required Stage B artifacts

Before training:

1. `V0_2_STAGE_B_CONTRACT.md`;
2. `stage_b_split_manifest.json`;
3. `stage_b_experiment_manifest.json`.

The experiment manifest must record:

- contract SHA-256;
- source commit;
- Stage A dataset and provenance hashes;
- layout- and morphology-manifest hashes;
- exact train/validation layout IDs;
- inherited v0.1 architecture and optimization values;
- the authorized binocular adaptations;
- loss definition;
- seed list;
- deterministic settings;
- software and hardware environment.

After training:

4. one checkpoint and training log per condition × seed;
5. one machine-readable metrics artifact containing every layout-level value;
6. `STAGE_B_FIRST_LOOK.md`, a concise human-readable report;
7. an artifact registry with SHA-256 values for every Stage B output.

Stage B artifacts must be stored outside `datasets/discovery_small_v1/`.

---

## 11. Required first-look report

`STAGE_B_FIRST_LOOK.md` must contain:

### A. Integrity

- every verified source hash;
- exact discovery split;
- confirmation that held-out remained unopened;
- confirmation that Stage A artifacts remained byte-identical;
- admissibility-check results.

### B. Training

- exact inherited architecture and hyperparameters;
- parameter count;
- per-condition and per-seed stopping reason;
- learning curves;
- any invalid or optimization-unresolved run.

### C. Validation measurements

- full seed × layout table for `E_model`, `E_copy`, PSS, `E_shuffle`, ADI, and MSE;
- equal-weight descriptive aggregates;
- paired primary-minus-duplicated contrasts;
- raw PSS denominators.

### D. Interpretation

Use only language licensed by the data:

- whether the minimal predictor learned measurable discovery-layout skill relative to
  copy-last;
- whether correct action carried measurable predictive information;
- whether the primary and duplicated arms differed under this fixed first-look protocol;
- observed variability across the two validation layouts and three training seeds.

The report must repeat that primary versus duplicated compares the full morphology package
against a capacity-matched duplicated input and isolates no single binocular mechanism.

### E. Boundary

End with:

> Stage B provides the first exploratory predictor evidence for the fixed v0.2 two-eye
> substrate. It neither selects the next morphology nor authorizes held-out evaluation. The
> next experimental contract will be chosen only after human review of this report.

Do not include a speculative roadmap of unrun configurations.

---

## 12. Explicit non-claims

Stage B cannot establish that:

- two eyes are better than one;
- interocular separation caused any observed difference;
- the model learned metric depth or disparity;
- the primary morphology is optimal;
- any alternative configuration would improve the result;
- discovery performance generalizes to the four sealed held-out layouts;
- v0.2's self/world individuation claim is supported;
- a Phase 2 self-gate or Phase 3 screen has passed.

Stage B may establish only that, under this fixed exploratory protocol, the minimal predictor
did or did not show measurable action-conditioned predictive skill on the two unseen
discovery-validation layouts, and that the two already emitted arms did or did not differ
descriptively.

---

## 13. Change discipline

Freeze this contract, the split manifest, and the experiment manifest in one commit before
the first training metric is produced.

After freeze:

- no historical wording is silently edited;
- any outcome-independent technical correction is appended as a dated amendment;
- any change to data, split, model, loss, optimizer, seed list, stopping rule, or metric
  creates a new Stage B version;
- the original `stage_b_first_look_v1` remains reproducible and is never overwritten.

The completion criterion is procedural:

> Stage B closes when the three-seed paired first look has either emitted a valid report or
> emitted an invalid/optimization-limited report with its exact reason.

Success is not defined by which arm wins.

---

## 14. Pre-freeze amendment

### 2026-07-27 — Four surgical corrections from the executable v0.1 code

Applied **before** the freeze commit and **before any training or validation metric existed**,
so §13's post-freeze discipline is not engaged. Each correction is mechanical: it reconciles
this contract with the final executable v0.1 implementation, which §6.1 makes authoritative
over narrative descriptions. No scientific or statistical redesign was performed, and no
scientific choice was changed.

#### 14.1 The executable v0.1 ADI is preserved (normalized by `E_shuffle`)

**Evidence.** `experiment/seed_world/predictor.py:141-145`:

```python
def adi(e_true_action: float, e_action_shuffle: float) -> float:
    """ADI = 1 - E_true_action / E_action_shuffle (PREREG §8.4)."""
    ...
    return 1.0 - e_true_action / e_action_shuffle
```

invoked at `experiment/seed_world/train_predictor.py:145` as `"ADI": P.adi(E_model, E_shuf)`.
`predictor.pss` (`:134-138`) is `1 - e_model / e_copy`.

**Finding.** The executed normalizer is \(E_{\mathrm{shuffle}}\). The variant
\(\mathrm{ADI}=\mathrm{PSS}_{\mathrm{true}}-\mathrm{PSS}_{\mathrm{shuffle}}
=(E_{\mathrm{shuffle}}-E_{\mathrm{model}})/E_{\mathrm{copy}}\) is a *different quantity* and
is **not** what produced the reported v0.1 result. Executable v0.1 defines no symbol named
`PSS_true` or `PSS_shuffle`.

**Correction.** §8.3 already specified the executed formula and is confirmed, not changed;
its provenance is now stated explicitly. The name `ADI` and the formula
\(1-E_{\mathrm{model}}/E_{\mathrm{shuffle}}\) are preserved. No new ADI variant is created.

#### 14.2 The complete executable v0.1 loss is inherited; selection stays cosine-only

**Evidence.** `experiment/seed_world/predictor.py:105-107`:

```python
def predictor_loss(pred, target):
    """Training loss = mean cosine distance + 0.10 * mean latent MSE (PREREG §8.1)."""
    return cosine_distance(pred, target).mean() + cfg.LOSS_MSE_WEIGHT * latent_mse(pred, target).mean()
```

with `predictor_config.LOSS_MSE_WEIGHT = 0.10` (`:40`). Meanwhile
`train_predictor.py:55-61` defines `_val_cosine_error` using `cosine_distance` **only**, and
`train_one_seed` (`:91`, `:95`, `:104`) feeds that cosine history to both `is_plateaued` and
`select_checkpoint`. The reported errors (`model_error`, `copy_last_error`, `:129-131`,
`:124-126`) are cosine; MSE is reported separately as `latent_mse` (`:143`).

**Finding.** Executable v0.1 uses a **fixed composite loss** and a **cosine-only** selection
and reporting family. The two intentionally differ.

**Correction.** §7.3 now inherits the complete composite (equal-eye mean of
\(\cos + 0.10\cdot\mathrm{MSE}\)) rather than dropping the MSE term; §7.4 now selects and
stops on the equal-eye mean validation **cosine** error rather than on the §7.3 loss. §8 is
unchanged: `E_model`, `E_copy`, `E_shuffle`, PSS, and ADI remain cosine, with MSE secondary.
There is no loss comparison.

**v0.1 comparability.** Stage B PSS and ADI are numerically comparable to v0.1 **at the
metric-definition level**: identical formulas, identical cosine error family, adapted only by
an equal-weight mean over the two eyes. They are **not** a controlled scientific comparison —
the corpus, layouts, morphology, per-eye aperture, encoder input, and split all differ. Scores
must not be read across versions as an effect.

#### 14.3 Engineering Stages distinguished from scientific Phases

Added as §0.1. No document is renumbered.

#### 14.4 Residual initialization documented as it actually behaves

**Evidence.** `experiment/seed_world/predictor.py:82-85` (`build_model`) seeds and constructs;
the trunk's final layer is a plain `nn.Linear(t, self.latent_dim)` (`:73`) with PyTorch's
default initialization. Nothing zeroes it.

**Finding.** The residual head does **not** start near zero, so the common approximation
"\(\hat z_{t+1}=z_t+\Delta\) with \(\Delta\approx0\), therefore the untrained model begins at
copy-last" **does not hold** for this initialization.

**Correction.** §6.2 documents the actual behavior instead of asserting the approximation, and
§8.4 records the measured untrained-model error relative to copy-last, plus the mean magnitude
of the initial \(\Delta\), as a per-run **diagnostic** — not a gate and not a metric.

#### 14.5 What was deliberately not changed

The data boundary, conditions, split rule, seed list, architecture, optimizer, budget,
stopping rule, metric set, aggregation discipline, admissibility checks, non-claims, and the
required report structure are all unchanged.
