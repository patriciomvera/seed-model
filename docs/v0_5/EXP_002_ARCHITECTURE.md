# First meal and the value of individual histories

**Seed Model v0.5 · EXP-002 · 12 December 2026**  
[Protocol](../../v0_5/experiments/exp_002_first_meal/PROTOCOL.md) · [Results](../../v0_5/experiments/exp_002_first_meal/RESULTS.md) · [Replay](../../v0_5/experiments/exp_002_first_meal/results/Seed-EXP002.html) · [Post hoc calculations](../../v0_5/experiments/exp_002_first_meal/interpretation/review.json)

Giving one larva an early feeding opportunity often changed **who survived**. In the primary setting, the designated larva reached the end just as often with the offer as without it. A group headcount alone would have missed most of the change. This gives us a practical reason to preserve individual histories when evaluating a future predictive model inside Seed.

## What the intervention establishes

Five larvae share the same controller design. Each starts with empty private memory, an individual pose and its own random stream. Within a matched comparison, the same ID starts from the same state and random stream. We place one of the two existing prey directly ahead of that ID. Any larva can capture it. The opportunity ends when someone takes that prey, which can take several steps. Moving the resource changes what other larvae can see and reach, too.

In the primary comparison, peers are visible (C) and each returning prey gets a new random phase on its original orbit (R). We match phase draws by case, source and return number. The time of each return depends on the preceding capture. Each of the four cases has one control and five different recipients of the opening opportunity. All 20 offers count, including misses.

| Question | Matched control | Opening offer |
|---|---:|---:|
| Did the designated ID eat first, counting either source? | 4/20 | 12/20 |
| Did that ID survive to step 1,024? | 4/20 | 4/20 |

Three designated larvae gained survival, three lost it, one survived in both worlds and thirteen exhausted their reserves in both. See the [individual pairings](../../v0_5/experiments/exp_002_first_meal/results/matched.csv). The first meal was an outcome. Conditioning on who ate first selects larvae by their behavior and circumstances. The assignment comparison measures the effect of placing a shared resource in front of one larva.

### What a headcount misses

The original analysis recorded whether the set of survivors changed. B keeps peers physically present but hides them from the sensors. C makes them visible. The following **post hoc** breakdown distinguishes a change in membership from a change in group size. Each row covers the same four case blocks with five designated IDs per block.

| Peers and food returns | Identical survivors | Same count, different IDs | Different count | Designated ID survived, control → offer |
|---|---:|---:|---:|---:|
| Visible · random phase | 3 | **14** | 3 | 4 → 4 |
| Hidden · random phase | 1 | 7 | 12 | 6 → 5 |
| Visible · original schedule | 5 | 11 | 4 | 4 → 5 |
| Hidden · original schedule | 0 | 8 | 12 | 7 → 12 |

In 11 of the 17 changed sets in the first row, the designated larva's own survival status stayed the same. In those comparisons, following only that larva would miss the change among its peers. These 11 comparisons overlap with the 14 headcount-preserving changes.

The other settings matter. With hidden peers and the original schedule, the designated ID survived in 12/20 offers against 7/20 controls. With the same visibility and random returns the counts were 5/20 against 6/20. The four cases support a question about dependence on food dynamics. They give little basis for a general survival rule or an estimate of an interaction in a larger population.

## Same larva, same first reward, different second meal

A second, **post hoc** comparison holds the opening offer fixed and varies the return schedule. R draws a new phase on each return. F uses the original orbit at the current simulation time. In 11 visible-peer openings, the designated larva caught the repositioned prey as the first meal and received a positive associative update. The histories in each pair matched until the first return. Two of these eleven larvae survived under both schedules, four under neither, two only with random returns and three only with the original schedule. This comparison changes the subsequent environment. It does not estimate an effect of memory.

In the [offline viewer](../../v0_5/experiments/exp_002_first_meal/results/Seed-EXP002.html), select **001 · C · ID 2**. Watch the right-hand arena under each food-return rule. The two columns below compare those two runs. Within the viewer, the left-hand arena always shows the control for the selected schedule.

| Step | Random phase (R) | Original schedule (F) |
|---|---|---|
| 2 | ID 2 takes prey 0. Reserve reaches 0.9921875 and the association receives positive credit. | Same capture, reserve and update. |
| 10 | All recorded frames match through this step. | Same history through step 10. |
| 11 | Prey 0 reappears at a new phase. | Prey 0 returns on its original clock. |
| 14 | ID 5 issues a forward command of 0.2 body lengths. | ID 5 issues 0.6. This is the first command difference between runs. |
| 15 | ID 2 turns +20° in avoidance mode. | ID 2 turns −20° in approach mode. |
| 23 | ID 2 alone reaches prey 1. | ID 5 alone reaches prey 1. |
| 1,024 | ID 2 survives. | ID 2 exhausted its reserve at step 285. ID 3 survives. |

The second prey followed the **same trajectory through step 23**. The competitors reached it differently. Neither capture required a random tie-break. ID 5 moved differently before ID 2 did, but the order alone cannot show that ID 5 caused ID 2's turn. Both could react to prey 0.

## What this supports in the architecture

1. **Retain an individual record inside a shared world.** A model that predicts one survivor can be right about the count and wrong about every surviving ID. Evaluate membership, timing and reserve alongside totals.
2. **Keep the organism's information separate from the observer's.** The [controller](../../v0_4/seed_model/controller.py) acts from local input, bodily state and private history. The simulator can compare full worlds and identify the winner of a capture. The larva never receives that comparison or its observer ID.
3. **Separate writing a memory from using it.** A capture can restore energy, update a place reference and reinforce an eligible approach. The [experience architecture](../v0_4/EXPERIENCE_ARCHITECTURE.md) describes how a later decision can use that association. EXP-002 recorded positive updates. It did not selectively suppress them, so the contribution of that first memory to survival remains open.

## How this relates to current world models

These studies address different tasks. The comparison concerns what each system learns, who can access the prediction, and how a claim could be tested. We ran no external model in EXP-002.

| Research program | What the authors investigate | What Seed can test alongside it |
|---|---|---|
| [V-JEPA 2 and 2-AC](https://arxiv.org/abs/2506.09985) and [V-JEPA 2.1](https://arxiv.org/abs/2603.14482) | V-JEPA 2 learns visual representations from video. Its action-conditioned extension supports planning toward image goals. V-JEPA 2.1 develops denser spatial and temporal features. | Can a representation built from the larva's own observations distinguish a reachable prey from one another body will intercept? Test this before granting the predictor authority over behavior. |
| [Counterfactual World Models](https://arxiv.org/abs/2611.24778), Balestriero, LeCun and Varaku | The authors estimate what a different action would have produced under the same hidden disturbance. Their analysis identifies limits near discontinuities. | Here the experimenter changes prey placement or the phase at reappearance. A separate test could vary one motor command from a shared snapshot and score the larva's estimate against a discarded simulator branch. Separate free motion from contact, capture and exhaustion. |
| [DreamerV3](https://doi.org/10.1038/s41586-025-08744-2) and [Dreamer 4](https://arxiv.org/abs/2509.24527) | A learned model supplies imagined experience for training behavior. Dreamer 4 also studies learning from offline video and interaction data. | Seed records what an individual actually experienced during a finite life. A future experiment could compare learning from that history alone against adding imagined transitions under the same sensory and energy constraints. |
| [Genie 4](https://deepmind.google/blog/genie-4-a-new-generation-of-world-simulation/), Google DeepMind research preview | DeepMind describes a generative, interactive world that responds to user input in real time. | Seed uses explicit transition rules. Those rules let the observer check who could see a resource, which bodies made contact and who received energy. These event records could serve as targets for evaluating a learned simulator. |

A useful near-term test follows from case 001. From the same pre-action state, predict the consequences of continuing versus turning. Score predictions of the next local observation and energy change, then check whether access to that prediction changes the command and outcome. A separate first-meal memory experiment could preserve the food award while suppressing only the associated write, the place update, or both. These are proposed tests. EXP-002 establishes neither an internal counterfactual model nor a performance advantage over any of the systems above.

## Verification

The [protocol](../../v0_5/experiments/exp_002_first_meal/PROTOCOL.md) and [original results](../../v0_5/experiments/exp_002_first_meal/RESULTS.md) predate this interpretation. The 96 worlds reuse four starting cases. They are not 96 independent replications. The experiment documents sensitivity to an intervention within the simulator. It does not establish deterministic chaos or biological realism.

From the repository root, run the following read-only check with Python 3.10 or newer. It verifies the raw JSON digests, computes the membership breakdown, compares the pre-return histories and checks the command and capture sequence above. It needs only the standard library.

```sh
python -B v0_5/experiments/exp_002_first_meal/interpretation/review.py
```

The [script](../../v0_5/experiments/exp_002_first_meal/interpretation/review.py) accepts `--json` to print the underlying per-case values. The [original manifest](../../v0_5/experiments/exp_002_first_meal/SHA256SUMS) covers the experiment package. The later review files are separately versioned in Git.


### Reproducing the experiment from this branch

The pilot and EXP-002 are already present together on this branch. The [Windows handoff](../../v0_5/experiments/exp_002_first_meal/CODEX.md) describes the original ZIP delivery. From a checkout containing both experiments, skip the installation and parent checkout steps. Run the following from the repository root in a compatible Python environment. The two generation commands use a fresh output directory. The evidence remains unchanged.

```sh
python -B -m v0_5.experiments.exp_002_first_meal.check
python -B -m v0_5.experiments.exp_002_first_meal.simulate --workers 1 --out exp002-repeat
python -B -m v0_5.experiments.exp_002_first_meal.analyze --out exp002-repeat
python -B -m v0_5.experiments.exp_002_first_meal.check --out exp002-repeat
```

The [execution record](../../v0_5/experiments/exp_002_first_meal/results/design.json) identifies the source digests and software versions. Open `exp002-repeat/Seed-EXP002.html` locally to inspect the reconstruction. For the supplied replay, download the raw HTML from its file page or open it from the checkout.
