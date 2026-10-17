# EXP-004 local environmental contact cost

The [completed findings, deviations and review artifacts](RESULTS.md) retain
32 paired bundles, all individual outcomes and reproducibility details.

See [prospective protocol](PROTOCOL.md), [configuration](config.json),
[adapter provenance](adapter.py), [engineering evidence](ENGINEERING.md) and
the committed execution snapshot/record. The organism and historical records
remain byte-for-byte unchanged. This comparison does not establish learned
food recognition or close v0.4.

From repository root, retain the committed seal and checkpoints:

```powershell
python v0_4/experiments/exp_004_contact_cost/run.py --evaluate --workers 4
python v0_4/experiments/exp_004_contact_cost/run.py --validate --analyze --render
```

--evaluate reuses compatible atomic completed worlds. --max-worlds N bounds
new writes in one session, not the scientific stopping rule. Never prepare or
reseal at a later results commit. Analysis/rendering reject incomplete collection
and never run missing organisms. The fixed cohort is 32 fresh paired bundles,
64 worlds, 128 lives and 1,024 transitions, excluding four engineering worlds.

Download the generated views directory and open synchronized.html for case,
time, play/pause and speed controls. Labels and world properties are observer
information; contact causes never enter the organism. Full trace data, energy
ledgers, episode latches, candidate scores and event timelines remain available
for passive review without rerunning organisms.
