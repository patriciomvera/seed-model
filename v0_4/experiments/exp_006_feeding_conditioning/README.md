# EXP-006 solitary feeding and conditioning

See the [prospective executable protocol](PROTOCOL.md), [engineering record](ENGINEERING.md),
configuration, case manifest and execution seal. The reference is real inherited
EXP-005 C+ in a new solitary world. One candidate and its matched associative
disabled control test acquired bidirectional behavior and autonomous feeding.
This is a combined attribution/representation/retention/selection intervention.

Run locally from C:\seed-world-model:

```powershell
python v0_4/experiments/exp_006_feeding_conditioning/run.py --evaluate --workers 2
python v0_4/experiments/exp_006_feeding_conditioning/run.py --validate --analyze --render
```

These commands resume the existing seal. Never prepare/reseal completed evidence.
Large raw records/checkpoints and self-contained playback remain local, with a
committed hash manifest. Results are written to RESULTS.md; analysis and playback
are under results/<input_identity>/. Simulations do not run remotely.

Current status: complete fixed cohort, mechanical records valid, prospective
conditioning integrity failed. Read [the audit](PROVENANCE_AUDIT.md) and
[results](RESULTS.md). After any analysis regeneration, run:

```powershell
python v0_4/experiments/exp_006_feeding_conditioning/audit/finalize.py
```

The frozen analyzer's automatic mechanical-validity flag does not include the
discovered procedural failure. The audit preserves its numerical output and
explicitly fails prospective validity; no case is excluded or endpoint changed.
