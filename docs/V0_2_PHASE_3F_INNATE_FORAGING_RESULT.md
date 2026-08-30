# v0.2 Phase 3-F — Innate foraging probe (result)

**Marker:** `EXPLORATORY_INNATE_FORAGING_PROBE` · **Verdict:** `null` · **Scientific:** `false`

One integrated exploratory local run of the v0.2 survival ROM with motor authority and
continuous feeding. One organism identity, one registered seed, no seed search, no tuning, no
retry, no formal token, no notebook, no memory mechanism, no forced cue, action or outcome.
It is not a campaign, not a set of isolated mechanism experiments, and it establishes no claim
about general foraging competence.

**Every directed behaviour reported below is hard-coded instinct.** It is declared in
`INSTINCT_MANIFEST`, admitted in the 2026-08-30 `INSTINCT.md` amendment, and entered in the
Emergence Ledger as **not claimable**. Nothing here is evidence of emergence, and the
`searching behaviour` row of the pre-registered ledger is answered in the negative for this
condition: a preinstalled search routine now exists.

---

## 1. Provenance

| | |
|---|---|
| Command | `cd v0_2 && python tools/run_phase_3f_energy.py innate-foraging-probe --encoder real` |
| Run at | `da01ce6` (clean tree) |
| Protocol identity | `swm-p3f-0.4-innate-foraging-probe-v1` |
| Parent protocol | `swm-p3f-0.3-energy-foraging` |
| Encoder | real frozen DINOv2-small, via the guarded `Phase3FEncoder` |
| Wall time | 529.5 s (8.8 min), single run, no restart, no interruption |
| Instinct version | `0.2` |
| Policy source | `phase3f_instinct.survival_rom_v0_2` |
| `INSTINCT_MANIFEST` hash | `903942e9c7c833d3d5b8404e5b81fb074da3fe3d182f3db4e18ae28d67d394ec` |
| `settings_sha256` | `5c4275b15f591d77843f4d7cd385e592d85c9c3a61e7ca995fafdf0ce9177c97` (unmoved) |

Historical v0.1 preserved: `experiment/seed_world/instinct.py` still hashes to
`6ab7073a515706ad299d5555de12e83dbcb07eb8353c9d282e56eebbdce1ee45`, still declares
`INSTINCT_VERSION = "0.1"` and `POLICY_SOURCE = "instinct.random_walk_with_surface_clearance"`,
and still carries manifest `b73d6fca…`. The committed local-probe food schedule still rebuilds
to `704224d026ca346117f16d0af2be3adfd6b28ac4e7b6be93c367d805429ee480`. No historical artifact
was read, written or moved.

**Shape.** Condition `two_eye`, seed 0, role `discovery_training`, 2 layouts
(`p3d_layout_012`, `p3d_layout_022`), 8 bouts, horizon 192 transitions each (the registered
horizon, derived from `E_0`), 6 pre-declared sources per bout. 1536 transitions total.

---

## 2. What the organism was born with

One priority — *survive by maintaining energy; maintaining energy requires seeking food* — and
four rules that make it executable. The rules read the ordered `(left, right)` raw ray
distances of the binocular percept **already sampled at that step**, the organism's own energy,
and its own three-field working state. There is no fifth input.

| Rule | Fires when | Does |
|---|---|---|
| `avoid` | an extended surface within 1.2 units overlaps the ±40° forward sector | turns 20° toward the more open side, creeps 0.2 |
| `approach` | a compact patch — bounded on both sides by ≥1.0-unit depth steps, 3°–120° wide | turns to the nearest support turn reducing the offset, advances 0.6 (0.2 while still turning) |
| `persist` | a pursued patch vanished ≤4 steps ago (≤6 when hunger ≥ 0.5) | steers on the retained trace, corrected by its own executed turn |
| `explore` | nothing above fired | the inherited v0.1 random walk, unchanged in parameters and draw order |

Arbitration is exactly `avoid → approach → persist → explore`.

**Excluded, structurally:** true world layout, global coordinates, god-view, object identities
or `kind` labels, bounding boxes, food identity, food coordinates, true distance or bearing to
food, routes, waypoints, target poses, future observations, progress flags, scene-wide
normalization, other-agent hidden state, global aggregates, learned food cues and episodic food
memory. None of these has a parameter to enter through.

---

## 3. The twelve integrated observations

**1. Does it explore when no compact signal is visible?** Yes. 261 of 1536 transitions (17.0%)
took the inherited random walk, and they are exactly the transitions on which no rule above
exploration fired.

**2. When a compact signal is visible, does the executed action orient toward it?** Yes, and
on approach steps without exception. Over all 1067 visible-cue transitions, 652 turned toward
the cue, 360 were already aligned (zero turn), 55 turned away — **94.8% toward or aligned**.
Over the 849 approach transitions alone the figure is **100.0%**: 489 toward, 360 aligned,
**0 away**. All 55 away-turns are avoidance steps, where an immediate broad obstacle outranks
the visible signal by design. The two numbers are reported side by side rather than the
flattering one alone.

**3. During a continuous pursuit bout, does the median absolute cue offset decrease?** Yes.
Across 51 visible-pursuit bouts of at least four steps, the median absolute cue offset falls
from **0.3808 rad (21.8°)** in a bout's first half to **0.0918 rad (5.3°)** in its last half.
41 of 51 individual bouts fall.

**4. Does post-hoc distance to the true food decrease during pursuit?** Yes — **sidecar
evaluation only**. Median true body-to-source distance falls from **9.613** to **7.501** world
units across the same bouts; 38 of 51 individual bouts fall. This is a measurement of a
hard-coded rule, computed after the fact from god-view positions the organism never received,
and it is classified `artifact_or_debugging_intervention` in the ledger.

**5. Are broad surfaces treated differently from compact signals?** Yes, and the difference is
made from ray geometry alone. 371 transitions saw an immediate extended surface and every one
of them avoided; 849 approached a compact patch. On 218 transitions both were present and
avoidance won, as the arbitration order requires. A wall is never read as a compact target at
any approach distance, and relabelling a polygon's `kind` leaves the decision bit-identical.

**6. Does the organism feed naturally?** Yes. **7 natural feedings** across 8 bouts; 5 of 8
bouts fed at least once. Every feeding was a real contact resolved by the environment from
privileged state — no forced outcome, no fixture.

**7. Does it continue living after feeding?** Yes, on every occasion. Energy was restored to
the registered `1.0` at all 7 feedings, the bout continued, and the organism lived a mean of
**86.8 further transitions** after its last meal, still moving and still searching. No bout
ended in `FED`.

**8. Does any single organism feed at least twice?** Yes, in **2 of 8 bouts** — episode 3
(meals at t=28 and t=113, 85 transitions apart) and episode 6 (t=25 and t=163, 138 apart). In
both, the second meal was a different pre-declared source, reached after the first was consumed
and the organism had gone back to searching.

**9. Mode counts.**

| Mode | Transitions | Fraction |
|---|---:|---:|
| approach | 849 | 55.3% |
| avoid | 371 | 24.2% |
| explore | 261 | 17.0% |
| persist | 55 | 3.6% |

**10. How many proposed actions were replaced before execution?** **Zero**, on all 1536
transitions. The executed action equalled the declared instinct action every time; the only
permitted difference is the registered bodily-weakness rule, which scales translation and
leaves rotation untouched, and that is asserted per step rather than assumed. No learned value
selector was consulted.

**11. Collisions, time-to-food, energy.** 211 collisions in 1536 transitions — **13.7%** —
with zero transitions of zero displacement. Capped time to first food per bout:
`98, 192, 4, 29, 146, 192, 26, 192` (median **122**; 192 is the cap, meaning no meal). Final
energy per bout: `0.633, 0.000, 0.266, 0.695, 0.820, 0.000, 0.891, 0.000`. Outcomes: **5
HORIZON** (alive at the registered horizon), **3 STARVED**. There is no `FED` outcome in this
condition, because feeding no longer ends a life.

**12. Is every claimed behaviour classified in the Emergence Ledger?** Yes — see §5. Ten new
rows join the pre-registered set, six of them `hard_coded_instinct` and all six not claimable.

---

## 4. Functional closure

The minimum pattern declared for this run, checked literally:

| Criterion | Result |
|---|---|
| at least one natural repeated-feeding sequence in the same organism | **met** (2 bouts) |
| median absolute local cue offset decreases during visible pursuit | **met** (0.381 → 0.092 rad) |
| median post-hoc food distance decreases during visible pursuit | **met** (9.61 → 7.50) |
| feeding restores energy and search resumes | **met** (7/7, mean 86.8 steps lived after) |
| zero privileged-input or action-authority violations | **met** (0 and 0) |

**All five met.** The mechanism is functionally closed on this one seed. That is a statement
about plumbing and about a hard-coded rule set doing what it was written to do — nothing more.
Three of eight bouts starved, and this single seed does not establish general foraging
competence.

---

## 5. Emergence Ledger

`emergence_ledger.json` — `6a9d49b7a335b717a603cbaf05e380f5939c3cbab407a3d5af38936f897720fd`.
Every behaviour classified into exactly one origin; anything that cannot be is not claimed.

**Hard-coded instinct — none of it claimable.** Exploring when no compact signal is visible;
investigating a compact perceptual discontinuity; orienting toward a visible local signal;
turning away from an extended near surface; continuing to pursue briefly after a signal
disappears; hunger lengthening pursuit persistence. Plus the pre-registered rows: hunger
existing and creating pressure, and unbiased random-walk locomotion.

**Hard-coded world physics.** A consumed source disappearing and the next becoming visible;
energy restored to full by contact; the world being impenetrable and the body sliding along
surfaces; food contact resolving hunger.

**Learned predictor / integrator.** Which perceptual transitions the forward model predicts
well — perceptual dynamics only, and no behavioural claim in this report rests on it. The value
head was **not** updated: no backward pass ran, and its hash is unchanged across the run while
the integrator's and forward model's moved.

**Artifact / debug.** The true body-to-source distance falling during a pursuit bout — a
post-hoc measurement of a hard-coded rule, from positions the organism never received. Also
the encoded field of view, and the smoke's forced-outcome fixture.

**Forfeited by preinstallation:** initial curiosity toward a perceptual discontinuity; generic
visual orientation; the first approach to anything seen; obstacle turning; short-lived pursuit
persistence; and searching behaviour as such.

---

## 6. Memory stayed out

| Check | Result |
|---|---|
| reads or writes the one-slot FED memory | **no** — 0 writes, 0 replays, slot unoccupied |
| replays a stored FED episode | **no** |
| uses the 50/50 STARVED/FED-memory loss | **no** |
| uses a learned food cue | **no** |
| serializes a learned food association | **no** |

The memory was set read-only for the whole condition, so a write would have raised rather than
passed unnoticed. The committed `food-memory-probe` code, command and artifacts are untouched
and still reachable by their own command.

---

## 7. Artifacts

Under `v0_2/experiments/phase_3f_energy_foraging_v1/_innate_foraging_probe/swm-p3f-0.4-innate-foraging-probe-v1/`:

| File | `manifest_sha256` | file SHA-256 |
|---|---|---|
| `innate_foraging_result.json` | `a2dd1b1a55925ff5d527ecc226c3e0cf48180255e6b36de5c739533aeb9d407a` | `ca5962338e445dbef28f19dd8b26197af58e280ae5a55192a1aecff7038f8655` |
| `emergence_ledger.json` | `6a9d49b7a335b717a603cbaf05e380f5939c3cbab407a3d5af38936f897720fd` | `cc072a307a2d6ac94fc9d0c5f749577c8622b77a0173788657c3ef0b2da0070f` |
| `instinct_manifest.json` | `eda98f924c7e884dc8728f446d230777ec959446f93f89efdb5eb9ba346620c4` | `9e49272bb15d16ce679cb5138b904f04b42a24b529de3c0d7b3cdce9d7bb92d5` |
| `innate_source_schedule.json` | `6aa07f42ae159326976861ad035692b7f5954f1fd21e6baeb1f672ac44f843fb` | `33f0a6083ba74dcebb67a104f07a85e080d71dad2adc1237c7f2bf94c6771ac6` |

Source, for reference:

| File | SHA-256 |
|---|---|
| `v0_2/seed_world/phase3f_instinct.py` | `99ed0ae248569dbd15d1adf14f2936b69afb5280a77f4bb94bfd8788c06f05cb` |
| `v0_2/seed_world/phase3f_innate.py` | `6c22f8271781eb055798b87bc57c5c22dcfeed9d18b0a5315ca1ee14911264ee` |
| `docs/INSTINCT.md` | `0d267ce73ba8711aee172141b3f0dbddfb7e5c5d52d7ec746689d13f2bd46dbd` |
| `experiment/seed_world/instinct.py` (frozen v0.1) | `6ab7073a515706ad299d5555de12e83dbcb07eb8353c9d282e56eebbdce1ee45` |

All artifacts are scalar and event-level JSON. No raw images, encoder outputs, latents,
tensors, weights, optimizer states, caches or machine identifiers are committed.

---

## 8. What this does not license

It does not license any claim that the organism learned to seek food, recognise food, search,
navigate or avoid obstacles — every one of those behaviours was preinstalled and is recorded as
forfeit. It does not license a claim about general foraging competence, about any control
comparison, about population-level behaviour, or about the historical organism. Three of eight
bouts starved. Verdict is `null`; no acceptance threshold exists for this condition; open
decisions **O7** and **O8** remain unresolved and no formal gate was run.

The next step is Patricio's: a Colab notebook is **not** authorized by this document and was
not created. It becomes authorized only if he reviews this local result and explicitly decides
that the innate survival approach worked well enough to continue.
