# EXP-003 completed exploratory comparison — 2026-10-12

Completed **64/64 independent bundles, 768/768 worlds, 1536/1536 lives**, horizon
1024, excluding the 24 engineering smoke worlds. No execution failures, optional
extension, resource compensation or geometry tuning occurred. The organism,
historical modules, previous runners/configurations/seals and records are unchanged.
Unrelated local v0.3 modifications remain outside this task.

Execution snapshot: `2bb250d8a97f3c1088bff176d30c3f6aa2ce691d`.
Input identity: `6a4865d099da44d3ddd4f3acb866d8842e57037dd30ac610c14b7fcfd250b12a`.
See the [prospective protocol](PROTOCOL.md), [configuration](config.json),
[manifest](case_manifest.json), [actual seal](execution_record.json) and
[engineering evidence](ENGINEERING.md).

## Review artifacts

- [Report with all planned reserve contrasts and every individual outcome](results/6a4865d099da44d3ddd4f3acb866d8842e57037dd30ac610c14b7fcfd250b12a/REPORT.md)
- [Machine-readable analysis, intervals, feeding allocation, visits and denominators](results/6a4865d099da44d3ddd4f3acb866d8842e57037dd30ac610c14b7fcfd250b12a/analysis.json)
- [All-case trajectory overview](results/6a4865d099da44d3ddd4f3acb866d8842e57037dd30ac610c14b7fcfd250b12a/views/overview.html)
- [Synchronized playback: all 64 cases with visibility, yield and obstacle selectors](results/6a4865d099da44d3ddd4f3acb866d8842e57037dd30ac610c14b7fcfd250b12a/views/synchronized.html)
- [Minimum 041](results/6a4865d099da44d3ddd4f3acb866d8842e57037dd30ac610c14b7fcfd250b12a/views/detailed_041.html),
  [upper median 048](results/6a4865d099da44d3ddd4f3acb866d8842e57037dd30ac610c14b7fcfd250b12a/views/detailed_048.html),
  [maximum 049](results/6a4865d099da44d3ddd4f3acb866d8842e57037dd30ac610c14b7fcfd250b12a/views/detailed_049.html)

Detailed selection uses D then case ID at ranks 0,32,63; no interesting cases
replace this rule. Longer object diagnostics are passive reconstructions of
recorded sensory scenes, not reruns of organisms. Early reconstructions must
match collected diagnostics exactly. Download HTML and neighboring case/atlas
files for local playback; GitHub displays their source rather than executing it.

## Principal and contextual reserve findings

D is the mean of four matched heterogeneous-minus-uniform pair-reserve contrasts.
Estimate **-.054701**, nominal percentile 95% interval **[-.071759,-.038298]**;
achieved half-width **.016730**. There are 53 negative and 11 positive case D
values, no ties. This is a prospectively specified exploratory estimate in the
declared model, not a biological threshold or food-recognition verdict.

| Context | Heterogeneous-minus-uniform reserve | Nominal 95% interval |
|---|---:|---|
| B / O0 | -.093178 | [-.136178,-.049688] |
| B / O2 | -.008635 | [-.032426,+.013591] |
| C / O0 | -.079330 | [-.128152,-.029885] |
| C / O2 | -.037661 | [-.063691,-.012547] |

The B/O2 average is unresolved, not equivalent. Assignment-specific results also
differ: H1-minus-U in B/O2 is +.038597 [.007687,.069075], while H0-minus-U there
is -.055868 [-.078959,-.034698]. Averaging assignments must not hide this contrast.
All six O2-minus-O0 reserve estimates are negative with nominal intervals below
zero; point estimates range -.295225 to -.112673. C-minus-B remains negative in
all three O0 food comparisons, while every O2 visibility interval spans zero.
All estimates and achieved widths are in the report/analysis.

Twenty thousand whole-bundle bootstrap draws are shared across paired contrasts.
Nominal intervals are not simultaneous family-wide guarantees. N=64 was chosen
for exploratory coverage/workload, not from the old pilot SD, as a discrimination
power calculation or with a .05 precision guarantee. No cohort extension followed
the results. Historical solitary worlds are context, not matched controls here.

## Individual failures, feeding and energy

Each cell has 128 lives. Horizon survivors were:

| Visibility / obstacles | U | H0 | H1 |
|---|---:|---:|---:|
| B / O0 | 52 | 32 | 40 |
| B / O2 | 4 | 0 | 6 |
| C / O0 | 39 | 22 | 29 |
| C / O2 | 5 | 0 | 5 |

Overall 234/1536 survive and 1302 exhaust. The 383 no-capture lives remain in
every endpoint and retain null source shares/first-capture times. Zero/one/two
survivor counts, absolute within-pair R gaps, role/source feeding shares and
early/full allocation are recorded per case and cell. Individual tables retain
source captures, first captures, offered/absorbed energy, cap loss and final energy.
No source-specific absorbed credit is invented for ambiguous simultaneous events.

Every life passed per-transition and complete energy accounting, with maximum
ledger residual zero. All were alive through 128 with energy at least .25.
Unfed exhaustion at 192 follows .75/(1/256). Feeding does not ensure endurance:
in declared minimum case 041/B/O2/H0, the two roles capture two and four times,
absorb only .125 and .25, and exhaust at 224 and 256. Their last meals are at
144 and 190. Its B/O0/U counterparts survive with 22 and 20 captures. These
histories expose absorbed supply and gaps without uniquely identifying why
feeding was missed. Nominal yield sum .5 never guaranteed delivered/absorbed food.

## Passive responses and limitations

Every O2 context has added-obstacle contributions in all 64 cases during the
early window. Each such cell has 32768 eligible obstacle opportunities (two
objects × two active organisms ×128×64). Contributing observations range
13241–13458 in B and 11698–11860 in C. O0 has no added obstacles, so those
diagnostics are explicitly empty/not applicable, not fabricated zero preferences.

Mean case approach-directed fractions among exposed obstacle observations are
.852–.859 in B and .833–.847 in C. These are geometric projections of actual
organism displacement toward pre-transition object centers, not inferred targets
or intentions. Prey movement is retained separately; stationary direction is
undefined. Single/multiple-target scenes are separate: for uniform O2, obstacle
contributions are 3197 single /10261 multiple in B, and 2536/9162 in C; all 64
cases contribute to both. Their scene-restricted denominators and nominal
case-level uncertainty remain explicit in analysis.json. Walls, the original
triangle and the companion may still supply cues in single-target scenes.

Nearby blocked motion is **not verified obstacle contact**. Pair rejection is
recorded separately, and walls/other geometry can also impede motion. No passive
collision replay was performed to attribute rejection to an individual octagon.
Neighborhood hysteresis distinguishes entry, initially-inside, repeated visits
and censoring; re-entry is not proof of memory. Longer views report available-life
observations rather than treating terminal bodies as behavioral proximity.

The moving prey and stationary octagons differ in motion, shape, size and contact
consequences. Their responses and ecological costs do not establish learned
food/non-food recognition or recognition of nutritional value. Matched cues and
a learning intervention are future requirements. Common angular support broadens
silhouettes, and conservative polygon rollback replaces historical disc sliding.
Those inherited embodiment limitations remain. Playback speed is not biological
time calibration; prey markers are readability cues, while exact octagon/body
polygons and quantitative coordinates come from the recorded world.

No extra quantitative post-hoc test was added. This narrative interprets the
planned contrasts and declared cases after execution. Neither a favorable finding
nor v0.4 closure is required; this comparison does not close v0.4.

## Artifact-only playback correction

Source review found that the sealed renderer could carry censored early visit
status beyond transition 128 on ordinary pages. Scientific records, all numerical
definitions/results and the sealed Python executable remain unchanged. The
[view-only repair](repair_views.cjs) gates visit status on actual diagnostic
coverage; later ordinary-page status is unavailable, not carried forward.
Detailed pages retain their full passive diagnostics. views/view_repair.json
records the repair script hash and every original/corrected ordinary-page hash.
This implements the declared missingness rule; it does not reseal or relabel data.

## Exact reproduction/resume commands

From repository root, retain the committed seal and checkpoints:

```powershell
python -m pytest v0_4/tests -q --basetemp=C:/seed-world-model/v0_4/.test-tmp-exp003-review-01
python v0_4/experiments/exp_003_food_value_obstacles/run.py --evaluate --workers 4
python v0_4/experiments/exp_003_food_value_obstacles/run.py --validate
python v0_4/experiments/exp_003_food_value_obstacles/run.py --analyze --render
node v0_4/experiments/exp_003_food_value_obstacles/repair_views.cjs v0_4/experiments/exp_003_food_value_obstacles/results/6a4865d099da44d3ddd4f3acb866d8842e57037dd30ac610c14b7fcfd250b12a/views
```

The evaluate command reuses all valid completed cells without rerunning them;
--max-worlds N bounds new writes in a session, not scientific stopping. Validation,
analysis and rendering never simulate missing worlds. Do not prepare/reseal at
the results commit. The original prepare/snapshot/seal/smoke sequence is in
PROTOCOL.md. A fresh numerical reproduction uses a separate clean clone at
execution snapshot 2bb250d8a97f3c1088bff176d30c3f6aa2ce691d, seals there, then
runs evaluation/validation/analysis/rendering. Apply the separately versioned
view repair from the completed handoff for corrected ordinary-page coverage labels.

Collection took 4634.10 seconds total (about 77.23 minutes), including the first
5.22-second checkpoint session and 4628.88 seconds for the resumed 767 worlds,
using four workers. Python 3.13.0, NumPy 2.3.3 and SciPy 1.16.2 are recorded in
the seal. Analysis streams 12 worlds per bundle; peak RAM was not profiled.
Browser QA uses Node.js, Playwright and installed Edge. Source/geometry/configuration
and atomic completed-world integrity support reproducible future passive analyses.

The final focused rerun passed 12 tests in 28.36 seconds; the pre-execution full
suite passed 117 tests. Completed-playback browser QA passed 54 representative
states and the 64-case index with zero JavaScript errors. Generated results
occupy approximately 916 MB (decimal); the largest individual artifact is
19.19 MB. Storage includes 768 compressed worlds, 36 passive reconstructions,
64 ordinary playback pages, 64 trajectory atlases and three detailed pages.
