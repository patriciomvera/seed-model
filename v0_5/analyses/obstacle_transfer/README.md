# What stays with a larva after the obstacles disappear?

**Seed Model v0.5 · Exploratory studies · 14 December 2026**

A larva rounded a corner in open water where a solid square used to be. Another larva, raised without obstacles, began swimming in a narrow band after finding food. Did one remember a barrier? Had the other found a shortcut?

We replayed individual decisions and compared copies of the same simulated larva. **A learned food cue, an unfinished turn and a remembered feeding place could each change the next hunt.** We found little consistent evidence that larvae avoided the former locations of barriers. In open water, a narrower search could actually delay the next meal.

## G04 · A narrower search took longer

G04 lived in clear water from birth. After the food refresh at step 192, its search widened, then narrowed after it caught prey at 314. Its first 88 movements were narrower than its last 88. The change was local to an episode. Across the 55 original survivors, 33 narrowed their search and 22 widened it. Repeated visits with similar headings did not become more frequent on average.

We made two copies immediately after the catch at 314. One kept the new feeding place. In the other we removed just that record once. Both retained the energy gain, visual associations, body position, prey and private random states. Both could learn again. **They reached the same next prey at the same location, 37 steps apart.**

![G04 from the catch at step 314 through the next catch. Keeping the feeding place took 72 moves and 14.41 body lengths. Removing it once took 35 moves and 9.79 body lengths.](G04.svg)

Each line ends at the next catch. The table below uses a different comparison, a fixed 64 movements after the first catch following the refresh. Width is the horizontal span of the body center in body lengths. The two groups used the same simulator and feeding layout.

| Paired starts in clear water | Mean width, kept / removed | Fed again, kept | Fed again, removed once | Kept place and changed return advance |
|---|---:|---:|---:|---:|
| Original G00–G63 | 2.14 / 2.75 | 42/64 | 62/64 | 58/64 |
| Fresh G64–G127 | 2.23 / 3.20 | 45/64 | 62/64 | 59/64 |

**Why did keeping the place sometimes cost time?** A return can replace an exploratory or persistent movement with a turn toward the remembered place and a short forward request of 0.2 body lengths. We kept the return turn but used the underlying movement's requested advance until the next catch or 64 moves. In the fresh starts, that change brought the count feeding again from 45 to 59. It explains part of the difference. Once positions diverge, the larvae can also see different prey.

After yolk depletion the simulation charges 1/256 of reserve per step, independent of distance. The extra 37 steps cost G04 37/256 of reserve before its next meal. These comparisons measure short-term feeding. They leave open whether larvae would learn a shortcut when a route becomes cheaper, or whether retaining a place improves lifetime survival.

[Full G04 results and intervals](g04/RESULTS.md) · [Case selection](g04/DESIGN.md) · [Fresh comparison plan](g04/CHECK.md) · [Original movements](g04/speed/advance.csv) · [Fresh windows](g04/fresh/windows.csv)

## O48 · A missing barrier and a missed cue

In the [first pilot](pilot/RESULTS.md), one larva in each pair grew up with food and obstacles, the other with food in open water. At step 512 we removed the obstacles and refreshed both prey. Only **23 of 64 pairs** had both larvae alive for the exchange. In the next 128 steps the 46 eligible recipients caught 106 prey with their own memories and 106 after exchanging both food records. Fourteen caught more, 13 fewer and 19 tied. By step 1,024, two had gained survival and four had lost it.

In [O48](pilot/follow48/README.md), the larva raised with barriers crossed the old sites before making the apparent detour. Its clear-water partner supplies a separate test. At step 522 we gave the controller a neutral score for one learned food cue, leaving the stored entry intact. Normal lookup resumed at 523. With the ordinary lookup it caught 12 prey after removal and survived to 1,024. With one neutral lookup it caught four and exhausted its reserve at 961. The effect of a single decision persisted long after the original record changed.

[Local protocol](pilot/PROTOCOL.md) · [All starts](pilot/data/starters.csv) · [Matched changes](pilot/data/within_host.csv) · [O48 decision audit](pilot/follow48/audit.json)

## G57 · What crossed the boundary into open water?

We moved the middle of three squares to form either a triangle or a horizontal row. At step 192 the squares disappeared and both food sources refreshed. Two tests asked different questions.

**Could a larva inherit a detour through food memory?** In 64 sets we copied the triangle or row donor's acquired records into identical copies of a recipient raised in clear water. The paths differed in 55 sets by step 256. Across 128 continuations, the body entered the donor's former site 84 times and the alternative site 87 times, counting each site once per continuation. A path could enter both. The paired difference was −2.34 percentage points, with a descriptive 95% interval from −11.72 to +7.03. In G30, G42 and G57, clearing the recipient's food records without using a donor reproduced all 64 frames of the apparent triangle effect. Those triangle donors had empty records.

**Could the last movement carry over?** In a separate sequence, larvae faced a triangle, then a row from step 96, then clear water. Eleven of 63 eligible histories still had a pending recovery maneuver at removal. Canceling only that maneuver changed the first command in five. In G57 it changed a −20° turn with forward motion to a +20° turn in place. The original caught nine prey and ran out of energy at 832. The altered copy caught two and ran out at 384. Both died, **448 steps apart**. The pending movement lasted one open-water step.

The two G57 tests used different recipients. A food record, the absence of a record and a short motor response can all affect a path. The dashed outlines in the replay are for the viewer. Seed stores no explicit barrier coordinates. This test leaves subtler effects of prior exposure open.

[Geometry results and limits](geometry/RESULTS.md) · [Layout plan](geometry/PLAN.md) · [Site entries](geometry/data/sites.csv) · [Empty records](geometry/blank/blank.csv) · [Recovery decisions](geometry/recovery/recovery.csv)

## Watch the four replays offline

Download each HTML file and open it locally in a browser. The files include their own data.

| Download | Where to start |
|---|---|
| [Obstacle transfer](https://github.com/patriciomvera/seed-model/raw/refs/heads/main/v0_5/analyses/obstacle_transfer/pilot/Seed-v05-Obstacle-Transfer.html) | Choose O48, then **First split** and **End**. Compare each recipient with its own copy. |
| [O48](https://github.com/patriciomvera/seed-model/raw/refs/heads/main/v0_5/analyses/obstacle_transfer/pilot/follow48/Seed-O48.html) | Compare **The loop** with **One missed cue**. Step from 521 to 522. |
| [Triangle, row and open water](https://github.com/patriciomvera/seed-model/raw/refs/heads/main/v0_5/analyses/obstacle_transfer/geometry/Seed-Geometry.html) | Select **G57 · Empty** and **G57 · Recovery** separately. In recovery, step from 192 to 193. |
| [G04 and 127 other starts](https://github.com/patriciomvera/seed-model/raw/refs/heads/main/v0_5/analyses/obstacle_transfer/g04/Seed-G04.html) | Choose **One place removed**, then **Forward distance**. Compare **64 moves** and **88 moves**. |

## Verify and reproduce

This supplement follows [EXP-004](../../experiments/exp_004_crossed_lines/RESULTS.md). It preserves the [simulator revision](https://github.com/patriciomvera/seed-model/tree/bdbb2467671cc0b95e05b89656c5a0afb1143e13) and the numbered protocols. O48, the empty-record and recovery controls, and the G04 analysis followed inspection of the paths. The final 64 starts were generated separately following the local G04 check plan. All findings concern this simulation.

From the repository root, use Python 3.12 and the standard library to check the files, decompressed traces and reported counts without running simulations.

```sh
python -B v0_5/analyses/obstacle_transfer/verify.py
```

The [figure script](figure.py) draws the two paths from the [G04 trace](g04/data/traces/G04.json.gz). For a full rerun use a separate copy of the relevant directory in place of the extracted archive in its instructions. Keep the original files for comparison.

[Reproduce the pilot](pilot/README.md) · [Replay one O48 decision](pilot/follow48/README.md#inspect-the-evidence) · [Reproduce the geometry study](geometry/README.md) · [Reproduce the G04 comparisons](g04/README.md)
