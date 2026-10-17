# V04-OBS-003 — Persistent mutual blocking without an aggression rule

**Recorded:** 2026-10-17 (America/Santiago).  
**Origin:** Patricio Vera's inspection of synchronized EXP-004 case 001 playback,
with solid red obstacles and green food, followed by a check of existing records.  
**Status:** Unexpected, post-hoc selected-case observation. No new simulation.

## Finding

**Two organisms following the inherited individual controller can enter a
persistent mutual blocking state, keep issuing movement commands, and exhaust
without feeding. No attack, restraint, or aggression behavior was added.**

The author's visual description was that organism 2 appeared to attack organism
1, preventing it from moving until both died. The records confirm prolonged
pair blocking and depletion of both organisms. They also reveal a striking
asymmetry: throughout the longest stationary interval, the other body affects
organism 2's recorded visual input, but produces no recorded visual exposure for
organism 1. The physical interaction nevertheless constrains both.

This extends [OBS-001](V04_OBS_001_JOINT_MOVEMENT.md) and
[OBS-002](V04_OBS_002_DIFFERENTIAL_SURVIVAL.md): shared individual rules can
produce apparent accompaniment, unequal survival, and a mutually harmful
impasse. Here the result is a property of the controller, body geometry,
encounter history and conservative collision resolver together. It exposes a
functional limitation of the present simulation as well as an unexpected
interaction pattern.

## Existing evidence and provenance

- Completed results commit: `5e8c73f7e47e4f28c75e7484368fa5cf989d15e5`.
- Execution snapshot: `ecd58a6df5cd2a3d992ce2a48eca20d2c6bb3e5b`.
- Input identity: `c3e4f94c3bb534f4d11a1df2eebb417190f0132db1d434224c0fa9c6ac4e127a`.
- [EXP-004 results][results], [case 001 playback][playback], and
  original checkpoints [K0][k0] / [K1][k1].
- [Reproducible extraction](exploratory_pair_blocking/analyze.py) and
  [derived measurements](exploratory_pair_blocking/analysis.json).

Case 001 was already the minimum K1-minus-K0 reserve case under the declared
representative-view selection rule. It was not newly substituted into that
selection. This blocking analysis and its time windows were chosen after
watching the animation; they are not prospective endpoints or estimates of
prevalence in the 32-bundle cohort.

## What happened in case 001 / K1

| Transition(s), inclusive | Recorded event |
|---|---|
| 7 and 21 | Organism 1 and organism 2 respectively incur one added-octagon contact debit of 1/64 reserve. |
| 25–29 | Pair-blocking solver events occur for both organisms. |
| 30 | Both achieve displacement; there is no pair-blocking event. |
| 31–188 | Every transition has a pair-blocking solver event for each organism. |
| **34–181** | **Both have exactly zero translation for 148 consecutive transitions.** |
| 182 | Small translation resumes; pair-blocking events still occur. |
| 183–188 | Both again have zero translation. Both exhaust at transition 188. |

Across their 188 active transitions, each organism has 163 transitions with
pair-blocking events and 159 with negligible translation (threshold 1e-6 L).
The longest joint stationary interval, 34–181, has **exactly unchanged x/y
positions**, rather than merely displacement below the threshold. Some
orientation changes remain possible, so "stationary" here means no translation,
not complete absence of bodily motion.

During those 148 transitions:

| Measurement | Organism 1 | Organism 2 |
|---|---:|---:|
| Transitions with pair-blocking events | 148 | 148 |
| Transitions with actual rotation greater than 1e-6 rad | 50 | 50 |
| Transitions under recovery authority | 98 | 98 |
| Transitions with recorded body visual exposure | **0** | **148** |
| Captures | 0 | 0 |
| Additional contact debit | 0 | 0 |
| Reserve before transition 34 | 0.60546875 | 0.60546875 |
| Reserve after transition 181 | 0.02734375 | 0.02734375 |

Both continue issuing positive effective forward commands throughout the
interval (minimum 0.008333333333333333 L). There are **no static-object or wall
blocking events** in this interval. The movement resolver records pair
conflicts, and its conservative rollback rejects translation. Recovery is
repeatedly invoked but does not produce translational escape during this run.

The visual-exposure diagnostic counts rays shortened by the other body by more
than 1e-9 compared with a passive body-absent observation of the same state.
The totals are 0 rays for organism 1 and 19,177 for organism 2 in this interval.
This supports asymmetric sensory access. It does not measure whether a visual
signal was useful, identify a chosen target, or establish an intention to attack.

Neither organism captures food anywhere in its life. Each energy ledger closes
exactly as `0.75 - 1/64 - 188/256 = 0`. **Pair contact itself carries no energy
charge in EXP-004.** The one debit per organism came from the earlier octagon
interaction; continued metabolism consumes the remaining reserve while no food
is obtained. The apparent attack is therefore not direct damage inflicted by a
companion.

## Matched K0 comparison

| Case 001 measurement | K0: no obstacle-contact cost | K1: obstacle-contact cost |
|---|---:|---:|
| Pair-blocked transitions per organism | 9 | 163 |
| Longest jointly stationary pair-blocking run | 2 transitions (26–27) | 148 transitions (34–181) |
| Captures, organism 1 / organism 2 | 0 / 20 | 0 / 0 |
| Exhaustion transition, organism 1 | 192 | 188 |
| Organism 2 outcome | Survives to 1,024 | Exhausts at 188 |

The matched world shows that this persistent impasse was not inevitable under
the same initial case with zero cost. Changing obstacle cost changes downstream
energy, actions and encounter history through the existing update rules. This
comparison does not isolate which intermediate change creates the persistent
blocking, or prove that removing the block alone would rescue either organism.
In particular, organism 1 already fails to feed in K0.

## Why the aggregate summary did not highlight it

The reported 528/334 contact episodes in K0/K1 refer to episodes with the added
octagonal obstacles. They do not count organism–organism blocking runs. The
raw records already retain pair solver events, accepted movement, authority,
visual exposure, feeding and energy. Playback made their joint pattern visible;
the observation can be verified without running the organisms again.

A pair-blocked transition is counted once per organism when at least one
solver event has `pair=true` for that role. Substep events are not treated as
independent encounters. Active transitions include the exhaustion transition
and exclude the terminal zero tail. A stationary pair run requires both
organisms to be active, both to have pair events and both to translate at most
1e-6 L on each transition. Runs use inclusive endpoints. These definitions
distinguish attempted overlap, accepted motion and energy cost.

From the repository root, reproduce the passive extraction using only the
Python standard library:

```bash
python docs/v0_4/exploratory_pair_blocking/analyze.py
```

The script verifies both checkpoint Git blob hashes, canonical record SHA-256
hashes, complete time coverage, feeding counts and exact per-transition energy
ledgers. It writes only the derived observation JSON, never the sealed records.

## Interpretation and development boundary

"Apparent attack" preserves the visual origin of the question. **Persistent
mutual blocking with asymmetric visual exposure** is the operational finding.
The synchronous resolver rejects conflicting candidates for both bodies; its
pair flags do not assign an aggressor or a victim. A programmed attack, deliberate
restraint, social dominance, or a measured informational benefit is not shown.

The observation is real within this simulator, with an explicit mechanical
implementation contributing to it. It does not establish a biological fighting
mechanism. It identifies a concrete future question about disengagement and
contact resolution without requiring that question to be solved now.

This note and the dated results addendum preserve the completed experiment,
its original report, settings, source snapshot, execution seal and scientific
records. No controller, collision rule, resource setting, cohort, or hypothesis
test is changed; no new experiment is authorized by this observation. EXP-003
analysis and v0.4 remain open.

[results]: ../../v0_4/experiments/exp_004_contact_cost/RESULTS.md
[playback]: ../../v0_4/experiments/exp_004_contact_cost/results/c3e4f94c3bb534f4d11a1df2eebb417190f0132db1d434224c0fa9c6ac4e127a/views/case_001.html
[k0]: ../../v0_4/experiments/exp_004_contact_cost/results/c3e4f94c3bb534f4d11a1df2eebb417190f0132db1d434224c0fa9c6ac4e127a/checkpoints/001_K0.json.gz
[k1]: ../../v0_4/experiments/exp_004_contact_cost/results/c3e4f94c3bb534f4d11a1df2eebb417190f0132db1d434224c0fa9c6ac4e127a/checkpoints/001_K1.json.gz
