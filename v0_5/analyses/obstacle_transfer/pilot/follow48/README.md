# O48 · What changed a single turn?

[Download the offline replay](https://github.com/patriciomvera/seed-model/raw/refs/heads/main/v0_5/analyses/obstacle_transfer/pilot/follow48/Seed-O48.html) · [Original pilot](../RESULTS.md) · [All four studies](../../README.md)

A reader noticed that larva B seemed to steer around a missing barrier. We checked the steps in that loop, traced the first decisions after memory exchange and replayed one decision with a neutral association score. We selected this case after viewing the [pilot](../PROTOCOL.md).

## The loop passes through the old barrier

In the replay, choose **The loop**. With its own memory, B crossed the former upper-left square at steps 958–961 and the lower one at 972–973. It was returning to the feeding place recorded at 910. After catching the lower prey at 982, it passed to the right of the lower square on the way back up.

The four avoidance commands in this view occurred at 984–987. All 154 visual bins reported the outer walls at each of those decisions. The later bend consisted of approach and return commands. The dashed squares are overlays for the observer. The route alone cannot establish that B stored a barrier location.

## One association changes the decision

The barrier larva B and the clear-water larva C had both survived through step 512. B retained a feeding place from 458 and had no active color entry. C retained both a place and a positive association with red food from 480. Compare each recipient with a copy of itself.

| Recipient and first change | Probability of approaching with own entry | With partner's entry | Same random draw | Own command | Other entry |
|---|---:|---:|---:|---|---|
| B at 513 | 0.75 | 0.95 | 0.8904 | Turn −20°, stay | Turn +20°, advance 0.2 |
| C at 522 | 0.95 | 0.75 | 0.8352 | Turn −20°, advance 0.2 | Turn +20°, stay |

Replacing just the color entry reproduced all recorded frames of the association-transfer branch in both recipients. Changing just the last feeding place preserved both original motor paths. When B received both stores, its path first differed from the association-only branch at 518. The place could matter in combination even though swapping it alone left the path unchanged.

## One missed cue

In **One missed cue**, the clear-water recipient C keeps its own memory. Only at step 522, the controller receives a neutral score for its food association. The stored entry stays in place. Normal lookup resumes at 523. Both copies start with the same random states and use the same draw for the altered decision.

| C after step 512 | Captures | Outcome |
|---|---:|---|
| Own memory | 12 | Alive at 1,024 |
| Full exchange at 512 | 9 | Alive at 1,024 |
| One neutral lookup at 522 | 4 | Exhausted at 961 |

The control with an unchanged lookup reproduced the original run. Temporarily substituting the alternative decision and independently neutralizing one returned score reproduced the same alternate frames and terminal signature. This establishes sensitivity to that decision in O48. It does not estimate how often such a change matters.

By decision 546 the opening records in the eight ordinary O48 continuations had expired or been updated. A changed turn can leave the organism in a different position, with different feeding opportunities, long after the original entry changes.

## Inspect the evidence

- [Probe script](probe.py) checks O48 against the [archived pair](../data/traces/O48.json.gz) and verifies the interventions.
- [Decision audit](audit.json) records the queries, draws, active entries, controller authority and selected visual checks. For example, inspect the keys `C`, `own`, `522`.
- [C at 522](C_one.json) and [B at 513](B_one.json) contain the one-decision alternatives. The [renderer](render.py) builds the replay from those records and the original pair.

To reproduce in a separate working copy, set `SEED_ROOT` to the absolute path of the [pinned source](https://github.com/patriciomvera/seed-model/tree/bdbb2467671cc0b95e05b89656c5a0afb1143e13) using the [pilot setup](../README.md). From the **pilot** directory run `python -B follow48/probe.py`, then `python -B follow48/render.py`. These two commands regenerate the files beside the scripts.
