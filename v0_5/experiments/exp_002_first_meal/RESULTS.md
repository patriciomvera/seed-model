# First meal | Seed v0.5 · EXP-002

**An opening opportunity made the designated larva much more likely to eat first. With visible peers and randomized returns, it changed which larvae survived in 17 of 20 comparisons, while the designated larvae still survived in 4 of 20.** There were three gains and three losses of focal survival.

[Replay the 96 worlds](results/Seed-EXP002.html) · [All 80 matched comparisons](results/matched.csv) · [All 480 lives](results/individuals.csv)

## What the intervention did

Each experiment starts with two moving prey and five independent controllers from the first pilot. One source, prey 0, starts directly ahead of one designated larva, beyond automatic capture range. A successful capture requires normal motion and allocation. We offered this opportunity to each of the five IDs in its own copy of the same world. Every comparison below uses that same ID in the control. Each of four pilot cases contributes five comparisons and one shared control per visibility and return setting.

The original pilot assigned random phases at birth and used periodic orbits thereafter. To test random returns, we randomized the point on each source's original orbit on every reappearance, preserving the food zones. The matched control uses the same change. We separately kept the original schedule to isolate the initial opportunity in the original ecology.

## Paired outcomes

| Returns | Peers | First to eat, control → offer | Survived, control → offer | Gained / lost survival | Survivor IDs changed | Mean change in steps active |
|---|---|---:|---:|---:|---:|---:|
| Random phase | C · visible | 4 → 12 | 4 → 4 | 3 / 3 | 17 / 20 | +52.65 |
| Random phase | B · hidden | 4 → 17 | 6 → 5 | 4 / 5 | 19 / 20 | −38.20 |
| Original | C · visible | 4 → 12 | 4 → 5 | 4 / 3 | 15 / 20 | +68.60 |
| Original | B · hidden | 4 → 17 | 7 → 12 | 7 / 2 | 20 / 20 | +225.60 |

All first-eater and survival counts have denominator 20 per row. Being first includes any prey, and shared earliest steps count for each participant. Neither shared event in the 96 worlds involved the focal larva. Active steps include the exhaustion transition and stop at 1,024. Hidden peers remain physical competitors. Changed survivor IDs include gaining or losing an additional survivor even if one ID stays the same.

### Who survived with visible peers and randomized returns?

Each cell below lists all surviving IDs. Bold denotes a surviving focal ID. A column gives the ID receiving the opportunity in separate replays. The control does not favor any ID.

| Case | Control | Offer to 1 | Offer to 2 | Offer to 3 | Offer to 4 | Offer to 5 |
|---|---|---|---|---|---|---|
| 000 | 3 | 2 | 1 | 1 | 5 | 4 |
| 001 | 1 | 2 | **2** | None | 1 | 2 |
| 002 | 3 | 5 | 1 | **3** | 1 | 3 + **5** |
| 003 | 5 | **1** | None | 5 | 2 | 3 |

The focal larva was first to eat in 12/20 runs. It caught the repositioned prey as the first meal in 11/20. All 11 received a positive associative update on that step. Four of those eleven survived. The twelfth first eater took the other prey at t115 in case 001, ID 3. ID 5 caught the repositioned prey at t176. That world had no survivor.

Among the 20 focal assignments, 4/12 first eaters survived, compared with 0/8 others. This is a descriptive comparison selected by behavior after the intervention. It cannot establish the effect of eating first. Each successful focal larva could also have had other advantages. The paired assignment comparison, which includes missed opportunities, was 4/20 versus 4/20.

## Replay case 001 first

Choose C, random phase. With an ordinary opening ID 4 ate first at t8, but only ID 1 survived.

| ID offered | First meal | First positive associative update | Second meal for this ID | Total captures for this ID | Outcome |
|---|---:|---:|---:|---:|---|
| 2 | 2 | 2 | 23 | 35 | ID 2 survived. It exhausted at t512 under control. |
| 1 | 2 | 2 | None | 1 | ID 1 exhausted at t256. ID 2 survived. |

Both received the same first meal, at the same time, with a positive update. Their subsequent access to prey diverged. Inspect the first 25 steps and then jump to the finish. This pair illustrates why a first feeding alone cannot guarantee survival.

## Limits and verification

- The intervention moves a shared resource. Its translated orbit lasts until first capture, so a missed opportunity can alter the scene for longer. In nine visible random-return worlds that first catch occurred after t8. This design estimates the total effect of the opening placement. It does not isolate reinforcement, food energy, competition or a pure timing effect.
- Only four original case blocks were reused. These exploratory comparisons share controls, starting conditions and random streams. Do not pool them as independent samples or generalize the direction of an effect to all worlds.
- The original pilot's eight controls replayed with the same capture claims and winners, contact events, energy trajectories, survival, availability, action modes and arbitration. Maximum absolute numerical deviation across checked continuous values was below 1.54 × 10⁻¹³. Small differences from the stored Windows run preclude byte identity. All 48 pairs of return schedules matched through the frame before the first reappearance.
- The 96 worlds contain 98,304 transitions, 4,173 captures and 4,147 within-horizon returns. Source availability, energy accounting, legal poses, terminal removal and unique allocation were checked on every world. All 20 rows of the summary were independently checked against raw trajectories.

See [the protocol](PROTOCOL.md), [summary](results/summary.csv), [verification](results/validation.json), and [local reproduction](CODEX.md).
