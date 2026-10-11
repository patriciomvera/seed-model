# EXP-001 shared-world feasibility pilot

The current implementation and fresh pilot are in [corrected/](corrected/README.md).
The root run.py and render.py delegate to that version. Governing design is the
restored [canonical D3 record](../../../docs/v0_4/README.md).

The original `config.json`, `case_manifest.json`, `results/`, and `REPORT.md` remain
the original simplified pilot evidence. It does not validate the inherited EXP-005
organism. Commits `f8f7048` and `0485929` preserve its source and execution history.

Run the corrected engineering checks with `python -m pytest v0_4/tests -q`.
