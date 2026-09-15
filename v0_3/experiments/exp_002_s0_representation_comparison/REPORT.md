# EXP-002 S0 representation comparison report

## Scope

This prospective exploratory S0 comparison evaluates the frozen three-arm configuration in
`PROTOCOL.md`. Its primary endpoint is restricted mean energy reserve over 512 transitions.
EXP-001 remains historical and is not pooled with these cases.

## Results

All 64 planned cases and 192 lifetimes completed. The primary local-minus-scene contrast was
`-0.0004463` restricted-reserve units (stratified 10,000-resample percentile interval
`[-0.0339850, 0.0316858]`). Secondary scene-minus-disabled was `-0.0020040`
(`[-0.0104614, 0.0054528]`) and local-minus-disabled was `-0.0024503`
(`[-0.0357163, 0.0295532]`). These intervals are descriptive.

| Arm | Mean restricted reserve | Mean restricted lifetime | Horizon survivors | Terminal lives | Never fed |
|---|---:|---:|---:|---:|---:|
| Memory disabled | 0.9185903 | 507.50 | 62 | 2 | 0 |
| Scene memory | 0.9165863 | 507.50 | 62 | 2 | 0 |
| Candidate-local memory | 0.9161400 | 506.47 | 62 | 2 | 0 |

Scene memory made 37,928 real lookup queries, with 103 negative retained hits, 99 differing-score
decisions, and 97 issued-action changes; it had no positive retained hits. Candidate-local memory
made 42,700 queries, with 920 positive and 5,703 negative retained hits, 5,031 differing-score
decisions, 2,923 issued-action changes, and 109 changes selecting retained positive evidence.
The disabled arm made no learner queries. These counts describe mechanism use, not mediation or
benefit. Candidate-local reuse was much more active but did not show a positive aggregate reserve
contrast in this fixed world. The 62/64 horizon-survival counts retain a substantial ceiling.

Machine-readable summaries and the all-case paired and mean-energy figures are in `results/`.

## Interpretation limits

The comparison concerns only the fixed uniform-food S0 world and declared start distribution.
It does not establish learned food identity, food-quality preference, navigation, environmental
reversal adaptation, biological equivalence, or a universally optimal memory. Memory storage
dimensions are logical fields; no memory-energy cost is simulated. Circadian regulation and
revised urgency remain deferred work.
