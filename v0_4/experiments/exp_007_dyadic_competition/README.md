# EXP-007 — Two larvae competing for moving prey

A prospective comparison of matched solitary lives, shared prey, physical contact
and mutual visibility, using the retained EXP-006 Part A L/D organism. Original
recovery and the 10-degree hunting alignment threshold remain fixed. The cohort
has 16 matched bundles, 160 worlds and 256 individual lives, each scheduled for
1,024 transitions. All computation runs locally on Windows.

The committed [protocol](PROTOCOL.md), config, case manifest, actual stream audit
and independent execution snapshot/seal define the experiment. The preflight
checks are recorded in [ENGINEERING.md](ENGINEERING.md).

After the committed freeze, resume from `C:\seed-world-model`:

```powershell
python v0_4/experiments/exp_007_dyadic_competition/run.py --evaluate --workers 2
python v0_4/experiments/exp_007_dyadic_competition/run.py --validate --analyze --render
```

Never prepare or reseal completed evidence. Large checkpoints and playback remain
local with hash manifests. The default synchronized playback is C L/L beside
C D/D, with both larvae per panel and trails off. P/B/C and matched S1/S2 views
are selectable. Playback QA uses isolated JavaScript and drawing-command frames;
no native-browser QA is claimed.

Results and retained evidence: [report](RESULTS.md), [findings](FINDINGS.md),
[individual rows](INDIVIDUALS.csv), [paired case rows](PAIRED_CONTRASTS.csv),
[execution closure](EXECUTION_CLOSURE.md) and [fixed representative descriptions](REPRESENTATIVE_OBSERVATIONS.md).
