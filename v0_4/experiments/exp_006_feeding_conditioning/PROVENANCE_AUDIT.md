# EXP-006 post-freeze procedural audit

The prospective freeze is2f4631c4e272e838bd6068b9b3c76355548b4479; seal commit8d77a77
preceded the first final evaluation case. Both commits were pushed normally.

During the fixed collection, a second partition defect was discovered:
`conditioning()` derives its private probe RNG from `c.seed_domain`, the case ID,
sign, phase and trial. It omits the engineering case identity. Consequently the
final disjoint smoke's controlled probes for engineering case IDs000 and001 used
the same draws as final cases000 and001. Direct comparison finds49/49 matching
draws in each of eight case/arm/sign combinations (L/D, both signs).

Autonomous initial worlds/private RNG streams use the full independently generated
case and remain disjoint. The separate, earlier provisional-domain resume test
incident remains recorded in ENGINEERING.md; it does not repair this second defect.

This violates the handoff's disjoint engineering requirement for conditioning.
The frozen automated validator checks mechanical records, not this procedural
fact; its hard-coded successful validity flag is insufficient. No prospective
conditioning claim or combined feeding-prerequisite closure is allowed.

Do not silently fix/reseal the run, discard cases000/001, extend the cohort or
replace seeds after collection. The original fixed32 bundles are retained and
completed for audit, with conditioning results labeled exploratory/descriptive.
The frozen implementation, protocol, source identity and seal remain unchanged.

`audit/finalize.py` is explicitly post-freeze reporting code, outside the frozen
top-level source glob. It preserves the original `frozen_mechanical_analysis.json`,
retains every numerical estimate/case/endpoint and sets prospective validity and
combined closure to false. It attaches the audit and adds prominent report
limitations. It neither simulates nor changes the intervention or inference rules.

Reproduction must run that audit after any frozen analysis regeneration:

```powershell
python v0_4/experiments/exp_006_feeding_conditioning/run.py --evaluate --workers 2
python v0_4/experiments/exp_006_feeding_conditioning/run.py --validate --analyze --render
python v0_4/experiments/exp_006_feeding_conditioning/audit/finalize.py
```

Live browser QA is separately unavailable: the in-app browser could not reach
localhost and native Computer Use stopped because it could not verify Chrome's
URL. The isolated JavaScript/canvas harness and visual inspection of its rendered
commands do not constitute native browser layout/input verification.

A future repaired experiment needs a new prospective record with explicit
partition-specific probe seeds and a test comparing every assigned engineering
and evaluation component. This run is not presented as that repaired experiment.
