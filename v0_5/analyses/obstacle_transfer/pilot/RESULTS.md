# After the obstacles disappear

Seed Model v0.5 · Exploratory pilot · 14 December 2026

**The same 106 catches hid different outcomes.** In the first 128 steps of open water, the 46 eligible larvae caught 106 prey when they kept their memories and 106 when they exchanged both stores. Under exchange, 14 caught more, 13 caught fewer and 19 tied. By step 1,024, six survival outcomes had changed. Two gained survival and four lost it.

**Did the larvae keep avoiding the missing barriers?** With their own memories, 15 of the 23 survivors from the barrier group and 16 of their 23 partners crossed a former barrier site within 64 steps. These runs give little evidence for a general tendency to avoid those sites. They do show that the acquired state can alter the fate of a particular individual.

## Two histories with food from birth

Each of 64 paired starts put two simulated larvae in separate arenas. Both had two stationary prey and the same sequence of replacement locations. One larva (B) faced three solid, opaque squares. One blocked a direct route to prey and two formed a gate toward the other prey. Its partner (C) had open water. The timing of subsequent food availability depended on capture times.

After step 512, all three squares disappeared and both food sources refreshed at identical positions for the pair. No free energy was awarded. Each survivor kept its own body, age, pose, reserve, orientation estimate, reflexes and random streams. Learning continued throughout. See [the local design](PROTOCOL.md) for the geometry, assignments and outcome windows.

| Original history | Starts | Catches 1–512 | Alive at 512 | Catches 513–1,024 | Alive at 1,024 |
|---|---:|---:|---:|---:|---:|
| B · Obstacles and food | 64 | 276 | 24 | 198 | 20 |
| C · Food in open water | 64 | 655 | 63 | 596 | 59 |

This table uses each larva's own memories throughout. Early losses contribute zero further catches. The obstacles strongly affected the chance of reaching the transfer. The two histories also differ in food exposure, position and reserve by then. Only 23 pairs still had both members alive. The remaining 41 survivors continued with their own memories. All 128 original starts are in the data.

All 64 B larvae experienced restricted movement. Obstacles appeared in the sensors on 19,656 of 25,883 B steps. A barrier limited some commanded movement on 7,414 steps. In a follow-up check, 15 of 40 early B losses had movement limited on every one of their final 64 steps. This includes partial restrictions. The measure cannot establish permanent immobilization or the cause of each death.

## Same recipient, four continuations

For each of 46 recipients, start from its own checkpoint. Copy either the partner's last feeding-place record, its visual associative state including the eligibility trace, both, or neither. Empty records count. A place record includes coordinates, update time and gain. At the boundary 35 recipients had a place record. Three caught prey on the first open-water step under both own and full transfer. All four continuations of a recipient start with the same prey and physical state.

| Acquired state | Catches 513–640 | Catches 513–1,024 | Never caught prey again | Median delay if fed | Entered by 576 | Recovered | Alive at 1,024 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Own | 106 | 402 | 2 | 23 | 31 | 37 | 40 |
| Both stores exchanged | 106 | 397 | 3 | 19 | 36 | 35 | 38 |
| Place exchanged | 110 | 391 | 3 | 22 | 35 | 36 | 39 |
| Associations exchanged | 100 | 367 | 2 | 23.5 | 30 | 30 | 36 |

Delay counts steps from 512 to the first new capture among those that ate. Recovery requires at least one positive net energy step by 576, a capture in 897–1,024 and survival at the end. Entry means the body center went from outside to inside one of the three former squares. The same regions were scored for the clear group. None of the 46 started inside. The dashed outlines are visible only to the viewer.

The first issued command difference and the first pose difference are recorded separately in [within_host.csv](data/within_host.csv). Over the common observation window of each comparison, 39 recipients changed their command at least once with both stores exchanged, 33 with place alone and 27 with associations alone. The counts for pose changes were also 39, 33 and 27.

## Does the source of the memory matter?

The totals above compare keeping and exchanging. The planned comparison instead asks what happens with memory acquired around **barriers** versus memory acquired in **clear water**, holding the recipient fixed. In B recipients this is own minus exchanged. In C it is exchanged minus own. Each pair contributes the average of its two differences.

| Recipient history | Memory source | Catches 513–640 | Catches 513–1,024 | Entered by 576 | Alive at 1,024 |
|---|---|---:|---:|---:|---:|
| B | B (own) | 51 | 191 | 15 | 19 |
| B | C | 54 | 205 | 18 | 19 |
| C | B | 52 | 192 | 18 | 19 |
| C | C (own) | 55 | 211 | 16 | 21 |

| Outcome | B memory minus C memory, per recipient | Descriptive 95% interval |
|---|---:|---:|
| First 128 steps, primary | −0.130 catches | −0.435 to +0.174 |
| All 512 open steps | −0.717 catches | −1.739 to +0.217 |
| Early entry to a former site | −2.17 percentage points | −10.87 to +6.52 |
| Survival to 1,024 | −4.35 percentage points | −15.22 to +6.52 |

The first row uses 103 catches with B memory and 109 with C memory. Percentile intervals resample the 23 complete pairs 10,000 times with seed 51205. The two directions stay together. These intervals include zero and leave room for both costs and benefits. Estimates apply only to the survivors eligible for transfer in this layout.

## Four replays to inspect

These examples were selected after seeing the outcomes. Select a shortcut in the HTML, then use **First split**, **Next catch** or **End**. All counts below refer to steps after 512 except for O44.

- **O02 · B.** The larva starts open water with no remembered place. Its partner has a record from step 496. With both stores exchanged it catches eight prey and survives. Keeping its own memories or transferring associations alone gives three catches and exhaustion at 794. Transferring the place alone gives zero catches and exhaustion at 602. The first change in movement under full transfer occurs at 515.
- **O42 · B.** Place alone reproduces the entire full-transfer sequence of poses, issued commands, energy and catches. Both branches catch 11 and survive. The original and associations-only paths coincide, with four catches and exhaustion at 923.
- **O11 · C.** The opposite outcome. With its own memories, C catches 11 and survives. With both stores from B, C catches none and exhausts its reserve at 631. Place alone gives two catches and associations alone gives ten.
- **O44 · B.** An early loss. Every one of its last 283 movements was constrained to some extent. This individual never reaches the exchange.

The other reversals of survival under full exchange are losses in O04 C, O07 B and O12 B.

## What this establishes

For an eligible recipient, a change between copies follows from the selected memory intervention and its downstream consequences. The simulator stores a food location and learned associations. It has no explicit map of obstacle positions. Differences can arise from food memories, cue associations or their interaction. A detour, an entry or a survival reversal alone cannot identify a memory of a barrier. The test also refreshes food at removal, so a simple before-and-after comparison would mix both changes.

The strongest limitation is early attrition. A useful next test would remove the barriers earlier at a fixed step in a fresh set of pairs. It would keep food present and increase the opportunity to observe matched individuals before prolonged obstruction selects which ones remain. A separate control could score crossings of equivalent regions that never contained barriers.

## Verification

The local protocol and simulation inputs are hashed in [design.json](data/design.json). The two complete runs used six and four workers. All output files under the data directory matched byte for byte on the same machine. Analysis checked 164,687 transitions, 128 starts, 225 continuations and 138 comparisons to own memory. The motion audit rechecked 294 sampled steps against the full obstacle solver. The replay audit verified 132,989 nonempty place records against the corresponding historical positions before display rounding. The viewer was tested offline across all 225 terminal outcomes and four CSV downloads. No existing experiment or organism module was edited.
