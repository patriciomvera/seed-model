# EXP-002 completed handoff — 2026-10-12 (America/Santiago)

**Completed:** 44/44 fresh bundles, 176/176 worlds and 264/264 lives, horizon
1,024. No recorded execution failures, optional extension, resource change or
pilot pooling. v0.4 remains open; this comparison is not phase closure.

Execution snapshot: `4ff1e18ae7d91733f6d21a4ffab7a37808973bd0`.
Input identity: `c7616a2f68041446eb3e154cd7d2fcd957f903ffc54db778c538289cd18e3185`.
[The committed protocol](PROTOCOL.md) predates evaluation execution;
[the seal](execution_record.json) binds actual runtime source/configuration and
manifest hashes. Resources, controller, simulator and both pilot records remain
unchanged. The pilot planning SD and N sensitivity are in [planning.json](planning.json).

## Review artifacts

- [Report: all 44 case summaries and 264 individual outcomes](results/c7616a2f68041446eb3e154cd7d2fcd957f903ffc54db778c538289cd18e3185/REPORT.md)
- [Analysis: estimates, intervals, effective settings, denominators and timestamp coverage](results/c7616a2f68041446eb3e154cd7d2fcd957f903ffc54db778c538289cd18e3185/analysis.json)
- [Full observer traces](results/c7616a2f68041446eb3e154cd7d2fcd957f903ffc54db778c538289cd18e3185/observer_traces.json.gz)
- [All-case trajectory atlas](results/c7616a2f68041446eb3e154cd7d2fcd957f903ffc54db778c538289cd18e3185/views/overview.svg)
- [Synchronized all-case playback](results/c7616a2f68041446eb3e154cd7d2fcd957f903ffc54db778c538289cd18e3185/views/synchronized.html)
- [Declared detailed representatives](results/c7616a2f68041446eb3e154cd7d2fcd957f903ffc54db778c538289cd18e3185/views/representatives.html)
- [Completed-view browser QA](results/c7616a2f68041446eb3e154cd7d2fcd957f903ffc54db778c538289cd18e3185/views/visual_qa.json)

Open downloaded HTML locally; GitHub displays source. Keep neighboring case pages
beside the all-case index. The three detailed cases are minimum 002, upper median
001 and maximum 000, using ranks 0, 22 and 43, ties broken by case ID.

## Primary reserve inference

Mean C-minus-B full-horizon restricted reserve is **-0.094106**, paired whole-case
percentile 95% interval **[-0.152704, -0.037174]**, from 20,000 fixed-seed resamples.
This supports an unfavorable total-visibility reserve difference in this model
and configuration, not an isolated recognition, learning or reciprocal mechanism.
Achieved half-width **0.057765** exceeds the chosen 0.05 planning resolution.
The fixed cohort is not extended. The small pilot's variance estimate was
uncertain; N=67 and 95 sensitivities were calculations, not additional runs.

Secondary descriptive reserve contrasts: B-minus-matched-A -0.254825
[-0.311543, -0.197067]; C-minus-matched-A -0.348931 [-0.409914, -0.287678].
Survivors were A1 35/44, A2 36/44, B 37/88 and C 26/88: 134/264 overall.
Terminal exhaustion remains an outcome with zero reserve tail, not missingness.
Within-pair imbalance and all individual failures remain visible. In maximum
case 000 C, role 1 survives with R=.676178 while role 2 never feeds, exhausts at
192 and has R=.069946. A favorable pair-level contrast is not mutual survival.
Fifteen cases have positive C-minus-B, counterexamples to a uniform direction.

## Planned secondary spatial results

Fixed timestamps 1..128: separation C-minus-B **-0.304733 L**,
nominal 95% interval **[-0.588402, +0.012979]**. The distinct D3 common
joint-alive-prefix contrast is **-0.242549 L**, interval **[-0.512680, +0.063916]**.
Both spacing differences are unresolved, not equivalence. Neither changes the
reserve inference. Intervals are nominal, not family-wide simultaneous guarantees.

All six lives per case remained alive through 128 with at least .25 reserve.
No early observations were missing or zero-imputed. Common B/C prefixes range
191–894. Contributing cases at timestamps 128, 192, 256, 512 and 1024 are
44, 22, 13, 3 and 0. Each case receives equal weight, regardless of its duration.
Later condition-specific views are supplementary and exclude terminal bodies.

## Exploratory dyadic movement

Definitions were fixed before the cohort, after pilot inspection. Whole-case
means and nominal intervals are descriptive; no new social mechanism is installed.

| Early C-minus-B measure | All eligible timestamps: mean [95% interval] | Excluding pair-contact rejection: mean [95% interval] |
|---|---|---|
| Both-moving fraction | -.072088 [-.132813, -.013139] | +.009658 [-.026941, +.040196] |
| Heading cosine | +.108895 [+.008631, +.210391] | +.068494 [-.037667, +.175859] |
| Realized direction alignment | +.052634 [-.054019, +.160318] | +.068511 [-.038835, +.177025] |

Each condition has 5,632 early eligible timestamps (44×128). Both move in
4,713 B timestamps and 4,307 C timestamps. Contact-free denominators are 4,879 B
(753 excluded) and 4,307 C (1,325 excluded); corresponding moving-direction
denominators are 4,487 and 3,983. Stationary direction is undefined, never zero.
Summary case means, not these pooled denominators, determine bootstrap uncertainty.

The C realized alignment mean is -.061800 [-.142452, +.021065], and 28 cases
have nonpositive early mean alignment. Increased heading similarity therefore
does not establish aligned realized travel. The changed contact-free pattern
highlights mechanical obstruction as an unresolved contributor; conditioning
on contact is not causal isolation. Matched A overlays lack shared depletion and
contact and remain descriptive independent-path references, not a pure null.
Common resource locations, inherited geometric responses and occlusion are other
unresolved explanations. No recognition, cooperation, intentional following,
learning contribution, adaptive benefit or herd/shoal behavior is demonstrated.
No post hoc quantitative analysis was added; the narrative interprets the planned
summaries and declared cases after execution.

## Exhaustion, provenance and limitations

130 organisms exhausted; 29 never fed and reached zero at 192, exactly
.75/(1/256). The other 101 exhausted after feeding. Every life satisfies initial
reserve + absorbed food energy - metabolic expenditure = final reserve, with
zero residual. Offered food can exceed absorbed energy due to the cap at 1;
capture count alone misses saturation and feeding gaps. Full histories, final
feeding times, motion, contact and authority remain in atomic checkpoints.
These identify an energetic deficit, not the unique cause of missed feeding.
In declared minimum case 002, both C roles capture twice, absorb .5 total, and
exhaust at 320. Their last feeding times are 150 and 120; the following 170 and
200 unfed transitions consume the remaining reserves. No resource adjustment
was introduced to change these outcomes.

The world is still 12×10 with two prey, orbit radius .75, speed .05, yield .25,
eight fully unavailable replenishment transitions, initial reserve .75 and cost
1/256. Both embodiment limitations remain: common angular support broadens
silhouettes; conservative polygon contact rollback differs from disc sliding
and can impede movement. Contact marks pair rejection, not every wall obstruction.
Finite angular coverage, mortality-limited later proximity and absent biological
time calibration remain limits. Arena rendering is an affine overview; quantitative
lengths come from recorded physical coordinates, not distances measured on screen.

### Emergence Ledger

| Recorded quantity or mechanism | Established origin | Attribution limit |
|---|---|---|
| Capture, replenishment, contact rejection and energetic exhaustion | Hard-coded world physics | No learned hunting claim |
| Approach, avoidance, recovery and return authority | Hard-coded instinct | Installed arbitration, not emergent policy |
| Learned latent-predictor contribution | Learned predictor | Absent from this organism |
| Total B/A and C/B intervention differences | Inter-agent interaction | Individual causal channels remain unresolved |
| Alignment, heading, separation, overlays and coverage | Artifact / debug / visualization | Observer measurements, never controller inputs or proof of coordination |

Bounded associations and anchor acquisition are experience-acquired state under
installed update rules; their contribution is not isolated by this comparison.

## Reproduction, runtime and storage

Run from repository root, retaining the committed execution record:

```powershell
python -m pytest v0_4/tests -q --basetemp=C:/seed-world-model/v0_4/.test-tmp-exp002-review-01
python v0_4/experiments/exp_002_shared_world_evaluation/run.py --evaluate --workers 4
python v0_4/experiments/exp_002_shared_world_evaluation/run.py --validate --analyze --render
```

The evaluate command validates/reuses all compatible completed cells and simulates
nothing new when all 176 exist. `--max-worlds N` bounds newly collected cells.
Analysis/rendering never simulate missing data. Do not prepare or reseal at the
later results commit. For a fresh numerical reproduction, use a separate clean
clone checked out at execution snapshot `4ff1e18ae7d91733f6d21a4ffab7a37808973bd0`,
run `--seal` there, then the evaluate and validate/analyze/render commands above.
The snapshot has prepared inputs but no scientific checkpoints.

Recorded runtime versions are Python 3.13.0, NumPy 2.3.3 and SciPy 1.16.2.
The first world took 4.49 seconds with one worker; the remaining 175 took 345.56
seconds with four workers (about 5.83 minutes total collection). Measured sessions
are in `collection_sessions.json`. Checkpoints and all review artifacts occupy
about 196 MB decimal (187 MiB); no individual artifact exceeds 10 MB. Full
cohort analysis/rendering load records in memory; peak RAM was not profiled.
Browser QA uses Node.js, Playwright and installed Edge, not simulation dependencies.
Atomic completed-world files preserve useful progress if interrupted.

The final full regression run passed 105 tests with zero failures/skips and two
historical Pillow warnings; [final_checks.xml](final_checks.xml) records results.
The execution snapshot was already verified before any evaluation seeds ran;
this later check does not retroactively establish its prospective timing.
