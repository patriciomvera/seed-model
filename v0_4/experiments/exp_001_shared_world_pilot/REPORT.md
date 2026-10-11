# EXP-001 shared-world feasibility pilot — exploratory report

> **Implementation deviation, 2026-10-11:** This report and its original results
> belong to the simplified implementation at `0485929`, not the intended inherited
> EXP-005 organism. The inheritance claims and the 64-case recommendation below are
> superseded. Preserve these observations as historical evidence only. See
> [the correction record](corrected/README.md) for the corrected pilot and its checks.

The fixed pilot completed **8/8 case bundles**, **32/32 worlds**, and **48/48
organism lives** at 1,024 transitions. It is exploratory: case bundles are the
independent units; neither organisms in a pair nor transitions are replicates.
It does not provide a formal hypothesis verdict or establish competition,
cooperation, flocking, or a causal mechanism.

The exact individual energy histories, captures, first-capture timing, terminal
states, contacts, action authority and exposure are retained in
`results/latest.json`; the case-level analysis is `results/analysis.json`.

| Quantity | Result |
|---|---:|
| Mean A1 restricted reserve | 0.21360 |
| Mean A2 restricted reserve | 0.32410 |
| Mean B pair reserve | 0.26449 |
| Mean C pair reserve | 0.26669 |
| Mean C − B pair reserve | +0.00220 |
| Mean B − mean(A1,A2) | −0.00436 |

Case-level C−B reserve ranged from −0.04795 (case 006) to +0.04479 (case
000), with median-ranked case 003 at zero. Matched joint-alive separation was
available for every case (416 or 555 transitions); the case-level C−B mean
separation values are retained in the analysis file and are not interpreted as
zero when unavailable. Cases 006 and 002/004/005 had only 416 eligible paired
transitions, making late-horizon visibility interpretation limited by exhaustion.

`trajectory_overview.svg` is the compact all-case synchronized view. The
predeclared detailed representatives are case 006 (minimum), 003 (median), and
000 (maximum), selected by C−B reserve then case ID. C exposure is measured as
the number of ray samples for which companion geometry was the nearer first
surface; B exposure is zero by intervention.

## Interpretation and next evaluation

The expected resource competition signal was not a pilot acceptance criterion and
is not established here. A/B mixes shared resources and physical space. C/B is
the total visibility intervention, including occlusion and any geometric response;
the near-zero mean and broad case range leave attribution unresolved. The energy
floor and limited joint-alive durations in half the bundles argue against a
longer-horizon formal estimate using this exact resource profile.

For the next preregistered evaluation, use at least 64 independent matched case
bundles (eight times this feasibility cohort) and prospectively increase initial
reserve or reduce the common drain enough to retain a substantial joint-alive
prefix across conditions. Apply that change uniformly to A1, A2, B and C; retain
this pilot unchanged. Predeclare the exact C/B endpoint and minimum eligible
joint-alive duration before execution.

## Emergence Ledger

| Observation class | Origin |
|---|---|
| Ray/body occlusion, contact, prey replenishment, exhaustion | Hard-coded world physics |
| Approach, avoidance, recovery, installed anchor return | Hard-coded instinct |
| Association and replaceable anchor updates | Acquired controller state |
| Shared-resource and physical-space consequences | Inter-agent interaction |
| SVG and observer exposure measurements | Artifact/visualization, not agent behavior |
