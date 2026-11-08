# EXP-007 — Two larvae competing for moving prey

## Execution closure

The fixed local Windows cohort contains all 16 assigned matched bundles, 160
worlds and 256 individual lives, each scheduled for 1,024 transitions. Collection
used two local CPU workers. No remote simulation, cohort extension, parameter
sweep or additional evaluation variant was used.

The EXP-007 source, protocol, controls, analysis, seed assignments and prepared
snapshot were committed before any evaluation outcome was inspected. The freeze
commit is `12599aafa4b711602b9b97b7490c92b56105958a`; the independent execution-seal commit is
`0d657db09652ac4de372c2aeb17c21072000fefd`. The input identity is
`e78bd8680c293214e40163882c6387fa2cac5c54f4f71c0ed7a084c03071bb20`. All 103 frozen source/input hashes and the inherited Part A
identity remain verified. Historical experiments were not prepared, resealed or
modified. The retained controller keeps original recovery and 10-degree hunting
alignment; D disables only associative acquisition/retrieval. No Part B recovery
or social rule is imported.

## Checks and collection

The full applicable v0.4 regression suite, including 11 new EXP-007 tests, passed
172 tests with no failures, errors or skips. Two inherited Pillow deprecation
warnings remain. The focused applicable suite passed 40 tests. Disjoint
engineering evidence includes 20 short smoke worlds, eight matched Part A
solitary verification lives and four instrumentation-off C verification worlds.
These are engineering checks, outside the evaluation cohort. The actual-stream
audit verifies 97 distinct component seeds and initialized RNG fingerprints:
83 evaluation, 13 engineering and one analysis stream. Intentional matching within
a bundle is explicit.

Every new world passed full passive mechanical validation before collection
completion. The separate full resume pass then validated and reused all 160
complete checkpoints, with zero new simulations. Initial collection took
1639.290 seconds; the full resume-validation pass took
707.008 seconds. The compressed raw collection contains
242,068,633 bytes. Validation checks actual mouth eligibility, unique awards and
tie RNG, replenishment, geometry, separate individual energy ledgers, private
memory chains, original recovery, sensory mode isolation, death removal and zero
tails. It does not infer an animal's intention from proximity or missing prey.

The paired arithmetic receipt independently computes reserve contrasts from
retained individual outcomes and must match the frozen analysis exactly. The
20,000 by 16 actual bootstrap indices are retained in `bootstrap_draws.npz`.
They materialize the generator, seed and stratified sampling rule committed in
the freeze; no new draw selection or analysis choice was made after collection.
The canonical index digest is
`4aea9d7e97da32d0ccfad680a2f6a61186a69ff77eb58ca483970c90cb18feee`.

## Results and playback evidence

[RESULTS.md](RESULTS.md) is the frozen generated report. [FINDINGS.md](FINDINGS.md)
interprets the results and links the complete supporting contrast and exposure
tables. [INDIVIDUALS.csv](INDIVIDUALS.csv) retains all 256 individual rows and
[PAIRED_CONTRASTS.csv](PAIRED_CONTRASTS.csv) retains all 16 paired case rows.
[REPRESENTATIVE_OBSERVATIONS.md](REPRESENTATIVE_OBSERVATIONS.md) labels post-hoc
first-event descriptions within the prospectively fixed representatives
000/007/015. These observations do not select or replace the full cohort.

The self-contained playback defaults to C L/L beside C D/D, both larvae per panel,
with trails off. P/B/C and matched S1/S2 controls are selectable. Per-role reserve,
captures, commands, actual motion, retrieval, contact, contest and replenishment
markers remain synchronized. Its isolated JavaScript/DOM/canvas checks exercise
all 16 cases, all five modes and times 0/1/128/1024, plus controls. Representative
drawing-command PNGs cover both color mappings and the solitary controls.
This QA does not claim native-browser layout, accessibility or trusted-input
coverage. The final check counts and artifact digests are recorded in
`completion_checks.json` and `artifact_manifest.json` under the result directory.
Large raw checkpoints and playback remain local; their hashes are committed.

Report: `C:\seed-world-model\v0_4\experiments\exp_007_dyadic_competition\RESULTS.md`

Playback: `C:\seed-world-model\v0_4\experiments\exp_007_dyadic_competition\results\e78bd8680c293214e40163882c6387fa2cac5c54f4f71c0ed7a084c03071bb20\playback.html`

Raw checkpoints: `C:\seed-world-model\v0_4\experiments\exp_007_dyadic_competition\results\e78bd8680c293214e40163882c6387fa2cac5c54f4f71c0ed7a084c03071bb20\checkpoints`

```powershell
Set-Location 'C:\seed-world-model'
python v0_4/experiments/exp_007_dyadic_competition/run.py --evaluate --workers 2 --validate --analyze --render
Start-Process 'C:\seed-world-model\v0_4\experiments\exp_007_dyadic_competition\results\e78bd8680c293214e40163882c6387fa2cac5c54f4f71c0ed7a084c03071bb20\playback.html'
```

The resume command validates compatible completed evidence and reuses it. Never
run prepare or seal on this completed experiment. The results commit is the commit
containing this closure; its exact SHA is reported to the user after the normal
push to origin/main. Unrelated v0.3 changes remain outside the scoped commits.

Final playback QA passed all 320 case/mode/time states and controls. The 32
drawing-command PNGs were generated; C frames 000/001/007/015 and P/B/S1/S2
control frames were visually inspected, covering both food mappings. This remains
isolated JavaScript/canvas and drawing-command QA, not native-browser QA.
