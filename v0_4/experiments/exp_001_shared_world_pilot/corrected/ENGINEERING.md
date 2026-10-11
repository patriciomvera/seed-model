# Corrected engineering evidence — 2026-10-11

The final full run completed **94 passed, 0 failed, 0 skipped**, with two Pillow
deprecation warnings in the historical v0.2 image-processor continuity check.
Machine-readable timing and per-test outcomes are in `engineering_checks.xml`.

Command: `python -m pytest v0_4/tests -q --tb=short --basetemp=C:/seed-world-model/v0_4/.test-tmp-correction-04 --junitxml=v0_4/experiments/exp_001_shared_world_pilot/corrected/engineering_checks.xml`.
The explicit temporary directory works around this host's default pytest temp
permission failure. It is a disposable, ignored fixture directory, not scientific data.

Checks compare all historical source modules with their Git objects, four seeded
legacy-disc trajectories for up to 256 transitions, controller input signatures,
experienced anchor acquisition, independent state/RNGs, exact shared body vertices,
binocular eye origins, twelve small-prey downstream input probes, fixed-scene B/C
occlusion, allocation distribution under role reversal, contested single consumption,
reappearance timing, symmetric contact, terminal removal/reserve/RNG handling,
configuration sensitivity, deterministic reruns, checkpoint corruption/mismatch,
atomic writes, completed-world reuse, and incomplete-cohort analysis rejection.
Eight historical test modules are ported with import/path adaptations only.

The two original dirty v0.3 files are outside the port and staging scope. The
original simplified pilot archive and analysis are preserved unchanged. Its
report receives a qualification, not replacement scientific findings.

No corrected pilot outcomes were available when these checks and the new execution
snapshot were prepared. The corrected seed domain and representative-case rule
were fixed before execution. View QA runs on completed output only.

After restoring the inherited birth-reserve clamp, all five focused historical
parity/locality checks passed again. Browser QA of both HTML pages and four case
views found zero JavaScript errors and no panel overflow; screenshots and
`visual_qa.json` accompany the views. The full cohort's 32 integrity-validated
checkpoints contain 48 complete lives. The energy ledger residual is zero for
every life. The first completed checkpoint remained byte-identical across resume
(SHA-256 `B9672ED23EA260ABA6FED9C00C17892519DBF56008163935F7F1018D5DBA8ECA`).
