# EXP-007 — Two larvae competing for moving prey

Prospective matched solitary/prey-only/contact/full-visibility comparison using
retained EXP-006 Part A L/D. Original recovery and10-degree alignment stay fixed;
no Part B pivot, social rule, R arm or migration.

See [protocol](PROTOCOL.md), config, seed manifest, actual stream audit and
independent EXP-007 execution snapshot/seal. Fixed16 matched bundles,160 worlds,
256 lives,1,024 transitions. All computation is local Windows work.

After the committed freeze, resume from C:\seed-world-model:

```powershell
python v0_4/experiments/exp_007_dyadic_competition/run.py --evaluate --workers 2
python v0_4/experiments/exp_007_dyadic_competition/run.py --validate --analyze --render
```

Never prepare/reseal completed evidence. Large checkpoints/playback stay local
with hash manifests. Default playback is C L/L versus C D/D, two bodies per panel,
trails off; P/B/C and matched S1/S2 are selectable. No native-browser QA is claimed.
