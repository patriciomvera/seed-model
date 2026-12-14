# G04 · The width of a hunt

Seed Model v0.5 · Post hoc case study and a fresh simulation check · 14 December 2026

**Retaining one newly acquired feeding place narrowed the route, on average. The larva was also less likely to eat again within 64 moves.** In 64 fresh simulations, allowing a variable advance during return while retaining the place raised that count from 45 to 59. The return rule influences both steering and how far the larva tries to travel.

## Reading the screenshot

G04 was selected from the right-hand Clear · Own panel in the order replay. It lived without internal obstacles. Both food sources were refreshed after step 192, including the source just caught. Actual positions are measured in body lengths. The trail in that viewer covers 88 movements, starting with the preceding position.

| G04 movements | Horizontal span | Distance swum | Captures | Directional recurrence |
|---|---:|---:|---:|---:|
| 1–88 | 1.91 | 20.84 | 2 | 27.4% |
| 193–280 | 4.62 | 23.29 | 0 | 1.4% |
| 227–314 | 7.29 | 26.92 | 1 | 1.4% |
| 315–402 | 2.11 | 18.01 | 1 | 13.7% |
| 937–1,024 | 2.85 | 17.97 | 1 | 42.5% |

The two middle windows ending at 280 and 314 overlap. The 227–314 window was chosen to show the excursion immediately before the next catch. The birth window was narrower than the final one. G04 expanded its search and later narrowed it again.

G04 caught food at 192. The bounded return attempt ended and the feeding-place record cleared at 256. From 257 through 314, 29 of 58 commands were exploration. The next capture at 314 wrote a new place. The following 88 steps had 43 return commands and four exploration commands. In an extra replay, increasing the remaining return counter at 255 from 1 to 65 narrowed the 257–314 span from 7.29 to 2.22. The next catch shifted from 314 to 326. This was one selected episode.

Among the 55 of 64 original larvae alive at 1,024, mean width declined from 2.85 in the first 88 moves to 2.29 in the last, with 33 narrowing and 22 widening. The mean distance swum fell from 21.46 to 19.15. Average directional recurrence changed from 20.0% to 18.6% (paired difference −1.4 percentage points, 95% descriptive interval −5.6 to +3.0). The observations do not establish improved predictability across the group. The nine early losses are retained in the intervention analysis.

## Change one stored place

Immediately after the first capture following the refresh, remove just that new place in a copy of the same recipient. Both copies keep the reward, prey, private random states, body, heading and learned visual state. Future captures can write normally. An empty place can change the next decision from a directed return to persistence or exploration.

For G04, both copies next caught prey-0 at the same position (5.0, 1.3307604692). The unchanged copy swam **14.41** body lengths over **72 steps**, arriving at 386. The altered copy swam **9.79** over **35 steps**, arriving at 349. Over the full 88-step window the latter swam farther in total, covered a wider band and made a second capture. Thus distance to one catch and total distance in a fixed window answer different questions.

## Paired comparison over 64 moves

| Group | Place | Mean span | Mean distance | Fed again | Mean capped wait | Total catches |
|---|---|---:|---:|---:|---:|---:|
| G00–G63 | Kept | 2.14 | 13.94 | 42 / 64 | 46.77 | 48 |
| G00–G63 | Removed once | 2.75 | 18.37 | 62 / 64 | 28.02 | 92 |
| G64–G127 | Kept | 2.23 | 13.93 | 45 / 64 | 46.42 | 58 |
| G64–G127 | Removed once | 3.20 | 17.77 | 62 / 64 | 29.69 | 91 |

All 128 were eligible and observed for the full window. In the original block, keeping the place narrowed 45 routes. In the additional block, it narrowed 46 routes. The latter block had 18 larvae feeding again only after removal, one only with retention and 45 with the same binary outcome. The new starts were generated after the original analysis and the local specification in CHECK.md. The simulator and layout family were the same.

| Keep minus remove | Original mean difference [95% interval] | Fresh mean difference [95% interval] |
|---|---:|---:|
| Horizontal span | −0.61 [−0.87, −0.37] | −0.97 [−1.33, −0.62] |
| Distance traveled | −4.43 [−4.97, −3.89] | −3.84 [−4.37, −3.33] |
| Fed again, percentage points | −31.3 [−43.8, −18.8] | −26.6 [−37.5, −15.6] |
| Wait capped at 64 | +18.75 [+13.91, +23.39] | +16.73 [+12.03, +21.27] |

The fraction feeding again is a short-window outcome. It does not imply that eliminating place memory improves lifetime survival. For example, by 88 steps the original group's counts were 58 versus 64.

## The motor rule matters

When return takes priority over exploration or persistence, the inherited rule normally requests a 0.2 advance. Actual movement can be scaled by energy. These two follow-up interventions change the advance only until the next catch or 64 moves. They leave turn selection intact at the intervention, with downstream changes possible.

| Place and advance rule | Original fed by 64 | Fresh fed by 64 | G04 next catch delay |
|---|---:|---:|---:|
| Keep, ordinary short return advance | 42 | 45 | 72 |
| Keep, use the underlying proposal’s advance on returns | 58 | 59 | 57 |
| Remove, request 0.2 on exploration or persistence | 58 | 52 | 45 |
| Remove, ordinary fallback advance | 62 | 62 | 35 |

All rows are out of 64 per group. The two interventions give evidence that the size of the requested advance contributes to the result. They do not match every realized speed or isolate a pure direction effect. Counterfactual paths can expose different prey and alter subsequent choices.

## Scope

The simulator charges 1/256 per transition once yolk is exhausted. It does not directly charge for distance, store an explicit route length or optimize a shortcut. The extra 37 moves in the G04 comparison cost 37/256 of reserve before the next catch. The food-place record stores the larva’s own position at positive net gain. Its expiration during active return can occur well before the maximum age. Neither the screenshot nor these tests show that the larva inferred a schedule or stored an absent barrier. There were no internal barriers in these C lives. A genuine shortcut test would vary availability of a more direct route while holding the reward and the competing path fixed.

Width is the horizontal range of body-center positions. Path length sums realized displacements. Directional recurrence counts positions with a visit within half a body length and a heading difference of at most 45 degrees at least 16 steps earlier in the same window. This proxy measures repetition, not forecast accuracy. A capped wait of 64 includes non-feeders and catches on step 64. The descriptive percentile intervals use 10,000 paired resamples with seed 40464.
