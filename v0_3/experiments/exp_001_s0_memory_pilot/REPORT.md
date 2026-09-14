# EXP-001 S0 associative-memory pilot report

**Status: completed exploratory pilot.**

## Run identity and completeness

- Protocol: [PROTOCOL.md](PROTOCOL.md)
- Frozen pre-run source SHA: `76532801a2562ef5946ccc3be4f0568a0d78d26f`
- Configuration hash: `5b04df790cf52785a2b91ecee9576a806f0d90eeecdaf8e537cd9091b7f8dc35`
- Manifest hash: `7c0d444a97cae04d2b517261fd3d439d1f68de82fab787c3107dd2edcc7aefaa`
- Evaluation: 32 planned paired cases and 64 lifetimes completed; no missing cases.
- Engineering smoke: two disjoint, 32-transition pairs completed and excluded.
- Analysis seed: 2026091401; 10,000 stratified paired bootstrap resamples.

All initial starts passed the frozen structural checks: body clearance, non-contact start, and at least two compact candidates with distinct permitted keys and directed actions. Sixteen cases used the base arena and sixteen its horizontal reflection.

## Primary outcome

Restricted lifetime was `T = min(first terminal transition, 512)`. The mean paired effect was **+0.03125 transitions** for enabled minus disabled memory, with descriptive stratified paired-bootstrap 95% interval **[0.0, 0.09375]**. There was one enabled win (case 007, +1 transition), 31 ties, and zero disabled wins.

Thirty-two enabled and 31 disabled organisms were alive at the 512-transition horizon. The 32 horizon-censored enabled lifetimes and 31 censored disabled lifetimes do not reveal eventual lifespan. This small exploratory pilot does not establish equivalence from its largely null restricted-lifetime contrast.

![Paired restricted lifetimes](results/paired_lifetimes.svg)

![Fraction alive](results/survival.svg)

## Secondary observations

| Outcome | Enabled | Disabled |
|---|---:|---:|
| Never fed | 0 / 32 | 0 / 32 |
| First-feed step, mean (range) | 9.97 (8–14) | 9.91 (8–12) |
| Feeding transitions / food instances | 624 / 624 | 604 / 604 |
| Lives with repeated feeding | 32 | 32 |
| Offered / absorbed energy | 156.0 / 69.5703125 | 151.0 / 68.4453125 |
| Metabolic accounting | 64.0 | 63.99609375 |
| Mean final reserve | 0.9240723 | 0.8890381 |

Equal sites did not imply equal absorbed energy because reserve saturation is part of the existing S0 resolver. Repeated feeding in this fixed reappearance setting is not evidence of learned navigation.

## Memory-use diagnostics

The enabled organisms all acquired updates (8,889 total); their largest lifetime peak was 15 retained entries and 3 trace occurrences, within the fixed bounds of 16 and 3. There were 6,021 multi-candidate approach decisions, 6,021 decisions with distinct candidate keys, and 5,439 with distinct action encodings. Passive retrieval diagnostics recorded 59 retained unexpired lookup hits, including zero-valued entries, 52 score-differing decisions, 50 changed selected candidates, and 50 actual issued actions different from the ROM proposal. The disabled condition recorded none of these acquired-memory events.

Thus the acquisition–retention–retrieval–action chain occurred during natural S0 experience, but it was sparse relative to the total approach opportunities. The records do not identify food labels, food quality, target identities, routes, or global places; a switch can also arise when one learned score is negative and an unknown candidate remains neutral.

## Resource accounting and limitations

Logical learner state, query/update counts, observer-log size, wall time, and simulated bodily energy remain separate. No memory energy cost was charged. This pilot used only the frozen default associative configuration and the approach-only authority opening: avoid, persist, and explore remained ROM-controlled.

The result applies only to this uniform-food, static S0 arena, initial-state distribution, 512-transition restriction, and current body/controller. It does not show survival improvement, learned food preference, food recognition, navigation, biological equivalence, or support for V03-H1–H4. Sparse retrieval/action opportunities are an important bottleneck for interpretation. No parameter retuning, additional cases, alternative memory family, S1–S3 world, or scientific follow-up was run.

## Auditable artifacts

- [Frozen manifest](frozen_manifest.json)
- [Compressed per-lifetime records](results/evaluation.json.gz)
- [Analysis output](results/analysis.json)
- [Smoke records, excluded from evaluation](results/smoke.json)
- [Paired figure](results/paired_lifetimes.svg)
- [Survival figure](results/survival.svg)

Case 000 was reproduced after evaluation for both arms. Its canonical JSON records, excluding no fields other than serialization representation, matched the saved deterministic scientific records exactly.
