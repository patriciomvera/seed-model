# Seed v0.5 five-larva pilot

[Play all four synchronized B/C lives](results/playback.html) · [Frozen protocol](PROTOCOL.md) · [Case data](results/cases.json) · [40 individual summaries](results/individuals.csv)

Across the four matched cases, visible peers (C) had shorter nearest-neighbor distances and more 3+2 proximity splits than hidden peers (B) during the common five-alive window. C also had lower movement coverage and more verified peer blocks in each common window. Whole-group alignment rose in two cases and fell in two. The results show different spatial arrangements under visibility, including frequent obstruction and separations into smaller groups. Sustained one-group travel and a consistent alignment gain were unestablished. The four pairs are the replicate units.

## Matched five-alive comparisons

The common window was transitions 1–191 in every pair. Each entry is B → C. Partition counts use the frozen 2.0-body-length rule. Whole and within-group alignment each run from 0 to 1. “Nonmoving” and “blocked” count living body-transitions. The columns can overlap, since a block can also shorten an otherwise moving step.

| Case | Mean nearest neighbor, body lengths | All five linked | 3+2 split | Other shapes | Whole / within alignment | Moving | Nonmoving | Peer-blocked |
|---|---:|---:|---:|---:|---|---:|---:|---:|
| 000 red | 1.49 → 1.25 | 14 → 49 | 15 → 38 | 162 → 104 | .493/.628 → .498/.614 | 79.3% → 76.5% | 198 → 224 | 201 → 266 |
| 001 green | 1.55 → 1.34 | 32 → 28 | 2 → 39 | 157 → 124 | .496/.577 → .476/.641 | 74.6% → 73.1% | 243 → 257 | 240 → 248 |
| 002 green | 1.62 → 1.52 | 27 → 29 | 5 → 36 | 159 → 126 | .439/.608 → .411/.518 | 80.4% → 76.9% | 187 → 221 | 198 → 254 |
| 003 red | 1.50 → 1.48 | 34 → 0 | 25 → 58 | 132 → 133 | .440/.571 → .499/.709 | 75.1% → 56.2% | 238 → 418 | 239 → 421 |

Case 000 had more time in both a single linked component and a 3+2 split in C. In case 001, C traded whole-world alignment for greater within-component alignment and spent much more time split. Case 002 showed the weakest all-five configuration change and lower alignment at both levels in C. In case 003, C never linked all five and combined the highest C within-group alignment with the lowest movement coverage. This was the clearest example of local alignment among movers coexisting with frequent obstruction.

At both sensitivity cutoffs, 1.75 and 2.25 body lengths, C still had more 3+2 frames in every pair. For all-five linkage, case 000 favored C and 003 favored B at both cutoffs. Case 001 tied at 1.75 and favored B at 2.25. Case 002 favored B at 1.75 and C at 2.25. Connected chains can link widely separated endpoints. In 000 C at transition 132, each of the two groups had alignment above .75, while the moving bodies combined were below .25. The [case data](results/cases.json) include every partition, sensitivity counts, defined-alignment denominators, and exact membership spells, including after attrition.

## Full lives and persistence

Five-alive configurations below use each arm's own exposure and the 2.0 cutoff. Longest spells count consecutive transitions with the same exact members. Late living counts refer to transition 1,024.

| Case / arm | Five alive | All five / 3+2 / other | Longest all-five spell | Longest multi-body spell | Final alive | Total captures | Nearby captures with adjacency lasting all 8 absent transitions |
|---|---:|---|---:|---|---:|---:|---:|
| 000 B | 255 | 44 / 32 / 179 | 16 | IDs 1,2 · 89 | 2 | 53 | 26 of 31 |
| 000 C | 191 | 49 / 38 / 104 | 27 | IDs 2,3 · 43 | 1 | 42 | 10 of 12 |
| 001 B | 319 | 52 / 17 / 250 | 17 | IDs 3,4 · 86 | 2 | 55 | 24 of 33 |
| 001 C | 191 | 28 / 39 / 124 | 15 | IDs 2,3 · 43 | 1 | 38 | 4 of 7 |
| 002 B | 191 | 27 / 5 / 159 | 17 | IDs 2,5 · 74 | 2 | 52 | 21 of 32 |
| 002 C | 191 | 29 / 36 / 126 | 10 | IDs 1,2 · 38 | 1 | 39 | 9 of 13 |
| 003 B | 255 | 34 / 25 / 196 | 11 | IDs 2,5 · 56 | 1 | 46 | 21 of 24 |
| 003 C | 191 | 0 / 58 / 133 | 0 | IDs 2,4 · 69 | 1 | 32 | 0 of 0 |

C lost its first larva at transition 192 in every case. B matched that exposure only in 002. B ended with two survivors in 000–002 and one in 003. C ended with one in every case. The same ID 5 survived in both arms of 003. In 000 B the two final survivors were neighbors with zero displacement and two verified peer blocks, while the two survivors in 002 B ended apart. Fewer bodies, less time alive together, and changing prey availability all shape the lifetime comparisons. Lower C capture totals and fewer captures with neighbors describe the total outcome of peer visibility under this two-source resource supply.

Nearby captures can combine shared food pursuit, chance proximity and physical blocking. In 000 C at t4–8, IDs 3 and 5 both closed on the prey that ID 3 captured, from 1.61 and 2.54 body lengths to 0.62 and 1.41. Only ID 3 qualified for the award. There were two simultaneous capture contests in the pilot, both in 001 B. Staying close through all eight absent transitions occurred in both arms, including with hidden peers. Recognition, familiarity, and learned social preference were outside this comparison.

## Validation and replay inspection

The [freeze](results/freeze.json) records 480 matching historical one- and two-body transitions, three-body rollback and role permutation, the common sensing snapshot, hidden-peer physical blocking, nearest neutral-body occlusion, terminal removal, one award for three eligible claimants, and deterministic traces under observer relabeling. It verifies 36 distinct actual private and allocation RNG states across the six case assignments and 48 distinct new component seeds. The collection audit checked all eight 1,024-transition records for matched births, body overlap and wall validity, single awards, reserve and terminal bookkeeping, and regeneration timing.

I opened the [self-contained replay](results/playback.html) in native headless Edge 158.0.4370.45 and inspected case 000 at transitions 2–4, where bodies moved with both food sources available and no captures or solver contacts. At t8 in C, ID 3 captured prey 1 with ID 5 nearby. They remained within 2.0 body lengths for four further transitions. At t25, B had only one moving body and three peer-blocked bodies, while C had five moving and two peer-blocked. At t27, C displayed a 3+2 split with two peer blocks, while B displayed 4+1. Colored outlines mark verified peer blocks and dashed lines show proximity edges. [Ordinary frame](results/qa-ordinary.png) · [Capture](results/qa-capture.png) · [Contact](results/qa-contact.png) · [Split](results/qa-split.png)

Browser checks exercised deterministic case selection, synchronized step/scrub, play/pause, trail toggling, capture jump and follow-up in all four cases. At t1,024 the browser's 40 ID/reserve/capture/exhaustion cells matched the raw trace to display precision. The [browser receipt](results/browser-qa.json) records the transition observations and zero browser errors.

## Runtime and Windows reproduction

One CPU worker on Windows 11 with an Intel i7-1165G7 and one numerical-library thread used **113.558 seconds** for simulation. Trace compression and write took **0.921 seconds**. The analysis and trace audit took **3.695 seconds**, and HTML generation took **0.993 seconds**. Peak working sets were **184.5 MiB** for simulation and **208.2 MiB** for analysis/render. [Simulation receipt](results/simulation.json) · [Render receipt](results/render.json)

The pilot is in the existing `C:\seed-world-model` checkout under `v0_5\experiments\five_larvae`. Its checked-out HEAD is `97cff99efb3152f929780e693c0b8d543a1e85d8`. Fetched `origin/main` is the closure commit `1a6470ad6e8d36b625e60f8d6b9cc5465aa79096`. Historical simulation source and configs match between those commits. Pilot files are local additions. The freeze digest is `aad010185c5628d71d00719d738d14b900667d8ae1eb8f13a406eab6b7266126`. The canonical raw trace digest is `be3bbcbb2d142933eb87f6b4b7de08d7f6cc07b2a7658f0f23f5612edb1d91ff`.

Use Python 3.13.0, NumPy 2.3.3 and SciPy 1.16.2. The browser check also uses `websocket-client==1.8.0` and Microsoft Edge. These commands create a fresh output directory beside the retained result.

```powershell
Set-Location -LiteralPath 'C:\seed-world-model'
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$pilot = '.\v0_5\experiments\five_larvae'
$out = Join-Path $pilot ('reproduction-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
python -B -m v0_5.experiments.five_larvae.run freeze --out $out
python -B -m v0_5.experiments.five_larvae.run simulate --out $out
python -B -m v0_5.experiments.five_larvae.run render --out $out
python -B (Join-Path $pilot 'qa\browser.py') $out
Start-Process (Join-Path $out 'playback.html')
```
