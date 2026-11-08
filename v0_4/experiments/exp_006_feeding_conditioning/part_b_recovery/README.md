# EXP-006B — Part B of EXP-006

Limited recovery follow-up; see [protocol](PROTOCOL.md), [original incidents](ORIGINAL_INCIDENTS.md),
[engineering checks](ENGINEERING.md), and the separate Part B snapshot/seal.
Only cases007/026/030/020/031 in L and D; ten original comparators and ten pivot
lives. No new conditioning experiment, extra variant or population inference.

After the committed freeze, resume locally from C:\seed-world-model:

```powershell
python v0_4/experiments/exp_006_feeding_conditioning/part_b_recovery/run.py --evaluate --workers 2
python v0_4/experiments/exp_006_feeding_conditioning/part_b_recovery/run.py --validate --analyze --render
```

Never reseal Part A or an executed Part B run. Large raw checkpoints and playback
remain local with committed hashes. Part A and unrelated v0.3 changes are preserved.
