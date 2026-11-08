# EXP-006B — Part B of EXP-006

Limited descriptive recovery check on five retrospectively selected Part A cases, each in L and D. Ten modified lives; ten stored original comparators; ten separate baseline verification reruns. No conditioning probes, R lives, new assignments, significance tests, feeding-gate reopening or migration run.

Part B freeze: `dc73fdede7dfef81dbd8d9bec7b53a88c81e520b`. Input identity: `9aaaa6685add238136315bf3e34fcb6017246f9fad0a20bedcedc9c6c714777a`.
Part A remains unchanged, including its 10-degree hunting alignment threshold, physics, learning, resources, source identity, checkpoints and seal.

## Ten paired comparisons

Counts are original → pivot. Rejected motions are individual attempted solver substeps; they are not independent contact episodes. Verified pivot means net committed-direction rotation reached 20 degrees within four active recovery attempts; it does not prove escape.

| Case/arm | Original-site result | Stationary count / longest | Rejected translation / rotation | Recovery activations | Rotating bouts / verified pivots / timeouts | Captures | Late captures | Exhaustion transition |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 007/L | no original qualifying incident | 0→2 / 0→123 | 2692→4055 / 1192→2048 | 22→63 | 62 / 62 / 0 | 24→0 | 6→0 | horizon→192 |
| 007/D | site not revisited | 2→2 / 234→123 | 8400→4055 / 6012→2048 | 46→63 | 62 / 62 / 0 | 8→0 | 0→0 | 605→192 |
| 026/L | revisited without stalling; stall recurred | 1→2 / 19→117 | 1900→3012 / 1062→1661 | 13→46 | 45 / 44 / 1 | 6→0 | 0→0 | 464→188 |
| 026/D | revisited without stalling; stall recurred | 2→2 / 222→117 | 7822→3012 / 5426→1661 | 42→46 | 45 / 44 / 1 | 5→0 | 0→0 | 434→188 |
| 030/L | site not revisited | 4→1 / 84→15 | 5208→821 / 4475→553 | 27→10 | 10 / 9 / 1 | 0→0 | 0→0 | 188→160 |
| 030/D | site not revisited | 4→1 / 84→15 | 5208→821 / 4475→553 | 27→10 | 10 / 9 / 1 | 0→0 | 0→0 | 188→160 |
| 020/L | no original qualifying incident | 0→2 / 0→128 | 2751→2262 / 994→3179 | 19→31 | 10 / 9 / 22 | 23→2 | 5→0 | horizon→304 |
| 020/D | site not revisited | 3→2 / 54→149 | 4064→4032 / 2870→1927 | 21→57 | 57 / 57 / 0 | 1→3 | 0→0 | 244→360 |
| 031/L | revisited without stalling | 1→4 / 8→169 | 1555→6873 / 769→3451 | 8→102 | 102 / 102 / 0 | 14→10 | 0→0 | 742→630 |
| 031/D | no original qualifying incident | 0→4 / 0→38 | 2554→2660 / 1251→1569 | 16→36 | 33 / 33 / 3 | 20→4 | 2→0 | horizon→340 |

## Each original incident: recurrence, escape and feeding

Site visits are evaluated over the entire modified life, not only at the original time. An unvisited site is not a successful escape. A location is unresolved if recorded contacts do not identify one object, one boundary or a verified adjacent-boundary corner.

| Case/arm, original span | Verified site | Modified classification | Modified recurrent spans | Actual absolute turn at site / rotating steps | Escape step (original / modified) | Capture after escape (original / modified) |
| --- | --- | --- | --- | --- | --- | --- |
| 007/D, 361–605 | object:obstacle-0 | site not revisited | — | not applicable | None / not applicable | None / not applicable |
| 026/L, 6–13 | object:obstacle-1 | revisited without stalling | [] | 51.875° / 4 | 16 / 15 | 22 / None |
| 026/L, 347–366 | object:triangle | stall recurred | [(61, 177), (179, 188)] | 840.000° / 42 | 371 / None | None / None |
| 026/D, 6–13 | object:obstacle-1 | revisited without stalling | [] | 51.875° / 4 | 16 / 15 | 22 / None |
| 026/D, 201–434 | object:triangle | stall recurred | [(61, 177), (179, 188)] | 840.000° / 42 | None / None | None / None |
| 030/L, 31–163 | wall:left, wall:top | site not revisited | — | not applicable | None / not applicable | None / not applicable |
| 030/L, 165–177 | wall:left, wall:top | site not revisited | — | not applicable | None / not applicable | None / not applicable |
| 030/L, 179–188 | wall:left, wall:top | site not revisited | — | not applicable | None / not applicable | None / not applicable |
| 030/D, 31–163 | wall:left, wall:top | site not revisited | — | not applicable | None / not applicable | None / not applicable |
| 030/D, 165–177 | wall:left, wall:top | site not revisited | — | not applicable | None / not applicable | None / not applicable |
| 030/D, 179–188 | wall:left, wall:top | site not revisited | — | not applicable | None / not applicable | None / not applicable |
| 020/D, 126–234 | wall:left, wall:top | site not revisited | — | not applicable | None / not applicable | None / not applicable |
| 031/L, 652–659 | object:obstacle-1 | revisited without stalling | [] | 40.000° / 2 | 664 / 60 | None / 110 |

Site rotation is accumulated on near-site active steps from the compared onset through its first net escape (or active ending). A null escape is death/horizon without the required net displacement of at least 0.5 body lengths from onset; it is not inferred from a pivot. Full onset geometry/bearings, in-place turns without rejected movement, failed-forward attempts/runs and every recovery bout (actual rotation, verified target, timeout, escape and later feeding) are retained in analysis.json. RESULTS.csv supplies additional ten-row fields.

## Scope and provenance

These cases were selected after Part A outcomes were viewed. Route divergence can remove or create encounters, and original RNG assignments do not force later draws to remain synchronized. The 020/L and 031/D controls can worsen: useful hunting is not required to be preserved by this test. No result supports a claim about the overall population or repairs Part A conditioning provenance. No second variant is run.

Report: `C:\seed-world-model\v0_4\experiments\exp_006_feeding_conditioning\part_b_recovery\RESULTS.md`
Playback: `C:\seed-world-model\v0_4\experiments\exp_006_feeding_conditioning\part_b_recovery\results\9aaaa6685add238136315bf3e34fcb6017246f9fad0a20bedcedc9c6c714777a\playback.html`
Checkpoints: `C:\seed-world-model\v0_4\experiments\exp_006_feeding_conditioning\part_b_recovery\results\9aaaa6685add238136315bf3e34fcb6017246f9fad0a20bedcedc9c6c714777a\checkpoints`

```powershell
Set-Location C:\seed-world-model
python v0_4/experiments/exp_006_feeding_conditioning/part_b_recovery/run.py --evaluate --workers 2
python v0_4/experiments/exp_006_feeding_conditioning/part_b_recovery/run.py --validate --analyze --render
Start-Process 'C:\seed-world-model\v0_4\experiments\exp_006_feeding_conditioning\part_b_recovery\results\9aaaa6685add238136315bf3e34fcb6017246f9fad0a20bedcedc9c6c714777a\playback.html'
```

Never prepare or reseal Part A or this completed Part B snapshot. Compatible complete variant checkpoints are hash-validated and reused. Large local records/playback are represented by committed hash manifests. See ENGINEERING.md, baseline_hashes.json, baseline_parity.json and the separate Part B execution record.

## Recorded finding

This one recovery change did not resolve the selected stalls and substantially
disrupted useful hunting. All ten modified lives exhausted, none captured prey
late, and the two sustained-hunt controls lost their horizon survival.

- The triangle stall recurred in 026/L and D at 61-177 and 179-188. Each body
  accumulated 840 degrees of absolute near-site rotation after stall onset,
  yet neither achieved the registered 0.5L net escape or fed again. The earlier
  obstacle-1 site was revisited without a qualifying eight-transition stall;
  the modified lives cleared it at step 15 but never captured food afterward.
- The original left/top corner in 030/L and D was not revisited. This is not a
  demonstrated corner repair. Both modified lives instead had a stall near
  obstacle-1 at 140-154, captured nothing and exhausted at 160 (original 188).
- 007/D did not revisit its original obstacle-0 stall, but the modified L and D
  lives developed triangle stalls at 5-127 and 129-191 and captured nothing.
  Their repeated verified pivots did not establish functional escape.
- 031/L revisited the original obstacle-1 site without a qualifying stall,
  achieved the net escape measure at 60, then captured at 110. It subsequently
  stalled at the triangle and exhausted at 630 with 10 captures (original 14).
- 020/D improved from 1 to 3 captures and 244 to 360 active transitions, but did
  not revisit its original corner and developed a long triangle stall. This
  limited gain is retained alongside the adverse outcomes.
- The useful-hunt controls worsened: 020/L went from 23 captures/horizon survival
  to 2/exhaustion 304; 031/D went from 20/horizon survival to 4/exhaustion 340.

Across 460 executed recovery bouts, 431 reached the target and 29 timed out:
24 had zero actual rotation, five had partial rotation. Four additional recovery
activations occurred at exhaustion without a later active pivot attempt. Thus
both physically blocked pivots and verified pivots without escape are present.
These are descriptive bout counts, not independent samples or significance tests.
No second variant, cohort extension, Part A amendment or feeding-gate reopening
was performed.

## Playback verification

All ten recorded original/pivot pairs passed 50 synchronized source/data/control
states in the isolated JavaScript/canvas harness. Drawing-command frames for every
pair at first recovery and t128 were visually inspected, with trails off and both
food mappings represented. This verifies generated code/data/control/drawing
consistency; native browser layout, accessibility and trusted input integration
were not tested. The playback is self-contained and can be opened locally.
