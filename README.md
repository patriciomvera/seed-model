# Seed Model

**How little does an organism need to learn from experience?**

Seed began with one simulated eye in a two-dimensional world. In v0.5, a larva spends energy, hunts moving prey and remembers where it last gained energy. We can change one part of its experience and watch what happens next.

**[Try the interactive replay on Hugging Face](https://huggingface.co/spaces/MrPatoVera/seed-model)** · [Technical sheet (PDF)](https://huggingface.co/spaces/MrPatoVera/seed-model/resolve/main/Seed-Model-Technical-Sheet.pdf) · [Reproduce the results](docs/REPRODUCIBILITY.md)

[Run the organism on CPU](https://huggingface.co/MrPatoVera/seed-model-v0.5) · [Explore 384 original lives and 22 memory transfers](https://huggingface.co/datasets/MrPatoVera/seed-model-foraging)

**Publication status** · Manuscript in preparation for arXiv.

Working title · *Seed Model: Emergence and Persistence of Individual Behavioral Differences in a Minimal Artificial Organism*

## What if one memory changed?

Open **Energy up front** at step 26. The two copies have the same body, energy, prey and random states. We changed only the coordinates of the remembered feeding place in one copy. Select **First turn** to see the opposite turns, then **Next meals** and **End**.

| E14 · Energy up front | Turn at 27 | Next catch | Total catches | Outcome |
| --- | ---: | ---: | ---: | --- |
| Original memory | +20° | 39 | 7 | Exhausted at step 398 |
| Copied location | −20° | 42 | 41 | Alive at step 1,024 |

The copy fed three steps later and lived longer. Select **With yolk** to reverse the transfer. Both copies survive.

**How often did that happen?** In 128 matched comparisons, 11 pairs first took different actions while both larvae were returning to a feeding place. We tested both directions in those selected pairs. All 22 coordinate transfers reproduced the donor’s next movement. **Only one changed survival.** This exploratory follow-up identifies a mechanism in the simulation. It does not estimate a general survival advantage.

[The same path can leave different memories](docs/v0_5/V05_OBS_001_MEMORY_AND_ACTION.md) · [All 22 interventions](v0_5/analyses/exp_003_memory/evidence/interventions.csv) · [Questions for complexity, chaos and free will](docs/v0_5/V05_OBS_001_MEMORY_AND_ACTION.md#questions-for-complexity-chaos-and-free-will)

## From one eye to five larvae

<picture>
  <source media="(max-width: 740px)" srcset="docs/figures/timeline-mobile.svg">
  <img src="docs/figures/timeline.svg" width="100%" alt="From one eye predicting a change of view to finding food, distinguishing obstacles and exchanging remembered places.">
</picture>

A turning point in [v0.4](docs/v0_4/V0_4_CLOSURE.md) was learning when to approach food and when to turn away from an obstacle. The evidence is [exploratory](v0_4/experiments/exp_006_feeding_conditioning/PROVENANCE_AUDIT.md) because two evaluation cases shared random streams with engineering probes. The study also missed its feeding target. The [timeline](docs/PROJECT_TIMELINE.md#from-one-eye-to-five-larvae) covers advances, corrections and open questions. [Download the 37-milestone atlas](https://github.com/patriciomvera/seed-model/raw/refs/heads/main/docs/SEED_EXPERIMENT_ATLAS.html) to explore the history offline.

## Findings from v0.5

| Study | What changed |
| --- | --- |
| [Five larvae](v0_5/experiments/five_larvae/RESULTS.md) | Seeing peers changed spacing and competition. Hiding them at 20 observed pursuit pauses left the next command unchanged in all 20. |
| [EXP-002 · First meal](v0_5/experiments/exp_002_first_meal/RESULTS.md) | With visible peers and random food returns, an early opportunity changed who survived in 17 of 20 comparisons. The designated larva survived in 4 of 20 with or without the offer. |
| [EXP-003 · Yolk](v0_5/experiments/exp_003_yolk/RESULTS.md) | After a 64-step wait for prey, 10 of 16 baseline larvae survived. All 16 survived with extra energy, whether supplied gradually or up front. |
| [EXP-004 · Crossed lines](v0_5/experiments/exp_004_crossed_lines/RESULTS.md) | After a memory exchange, 99 of 120 larvae recovered quickly, compared with 108 keeping their own memories. [Instinct follow-up](v0_5/analyses/exp_004_instinct/README.md) |
| [Obstacle removal · Exploratory](v0_5/analyses/obstacle_transfer/README.md) | O48 and G57 show how a food cue or an unfinished turn can affect a later hunt. In G04 a narrower search took longer. [Four offline replays](v0_5/analyses/obstacle_transfer/README.md#watch-the-four-replays-offline) |
| [EXP-005 · Memory relay](v0_5/experiments/exp_005_memory_relay/RESULTS.md) | After two transfers, C changed a command in 55 of 64 sets. In a separate E14 replication, the coordinate swap changed survival for 3 of 86 eligible up-front recipients. [Two turns at L3-035](https://github.com/patriciomvera/seed-model/raw/7c1c2dfbfa98ab7ef34e6f0818a534cbf66f3c87/v0_5/experiments/exp_005_memory_relay/Seed-L3-035.html) |

[Read the v0.5 closure](docs/v0_5/V0_5_CLOSURE.md) · [Download the full EXP-005 replay](https://github.com/patriciomvera/seed-model/raw/0cded0220a3147b696dcb51bcfb0b5289b4bc3dd/v0_5/experiments/exp_005_memory_relay/Seed-EXP005.html) · [Reproduce EXP-005](v0_5/experiments/exp_005_memory_relay/README.md)

**Next question.** Could an early meal change the body available for the next hunt? The current body stays fixed. [Development during a lifetime](docs/v0_5/README.md#development-during-a-lifetime) separates proposed changes in growth and metabolism from acquired experience.

## Explore the repository

- [Documentation map](docs/README.md) · [Original v0.1 study](docs/HISTORY_V0_1.md) · [Earlier research notes](docs/EARLIER_RESEARCH_NOTES.md) · [Proposed scope for 1.0](docs/PROJECT_EVOLUTION.md#proposed-scope-for-seed-10)
- [Replay source](v0_5/demos/e14/README.md) · [Test environments and commands](docs/REPRODUCIBILITY.md) · [Full EXP-003 replay](https://github.com/patriciomvera/seed-model/raw/refs/heads/main/v0_5/experiments/exp_003_yolk/results/Seed-EXP003.html)

## Author and citation

Patricio Vera · [Cite the software](CITATION.cff) · [MIT License](LICENSE)

Seed Model continues the research direction of [Lexical Consensus](docs/HISTORY_V0_1.md#relationship-to-lexical-consensus). Eva Meijer’s writing about communication across different *Umwelten* helped shape the question. The design, results and interpretations are the author’s own.
