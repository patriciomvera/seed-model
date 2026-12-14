# Seed Model v0.5 · Experiments and closure

**Closed on 14 December 2026.** [Read the closure and the v0.6 growth plan](V0_5_CLOSURE.md). The original research direction dates to 21 November 2026.

[Interactive E14 replay](https://huggingface.co/spaces/MrPatoVera/seed-model) · [Technical sheet (PDF)](https://huggingface.co/spaces/MrPatoVera/seed-model/resolve/main/Seed-Model-Technical-Sheet.pdf) · [Reproduce and verify](../REPRODUCIBILITY.md)

## [EXP-005 · The memory relay](../../v0_5/experiments/exp_005_memory_relay/RESULTS.md)

After two experimental transfers of feeding records, changing A’s environment changed at least one of C’s first 64 commands in 55 of 64 sets. In a separate replication of E14, exchanging the remembered coordinates changed survival in 3 of 86 eligible up-front recipients. Two gained survival and one lost it.

[Complete replay](https://github.com/patriciomvera/seed-model/raw/0cded0220a3147b696dcb51bcfb0b5289b4bc3dd/v0_5/experiments/exp_005_memory_relay/Seed-EXP005.html) · [Two turns in L3-035](https://github.com/patriciomvera/seed-model/raw/7c1c2dfbfa98ab7ef34e6f0818a534cbf66f3c87/v0_5/experiments/exp_005_memory_relay/Seed-L3-035.html) · [Code and reproduction guide](../../v0_5/experiments/exp_005_memory_relay/README.md)

## [Featured finding · V05-OBS-001](V05_OBS_001_MEMORY_AND_ACTION.md)

**The same path can leave different memories.** A post hoc study of EXP-003 paired 128 trajectories from each of two energy profiles. In the 11 pairs whose first command difference occurred on return, exchanging only the stored coordinates exchanged the next movement in both directions. [E00 and E14](V05_OBS_001_MEMORY_AND_ACTION.md) show how a difference can remain invisible for an entire run or change survival.

## [EXP-004 · Crossed lines](../../v0_5/experiments/exp_004_crossed_lines/RESULTS.md)

A hunted on a vertical line and B on a horizontal line. At step 512 the two exchanged acquired memories and stayed in their own worlds. Of 120 recipients, 99 recovered quickly and nine more resumed feeding later and hunted in the final window. The exchange changed survival for 15 individuals. Six survived only with the exchange and nine survived only with their own memories. The inherited controller can replace a remembered point with a new one. Whether an organism can learn the orientation of a feeding line remains open.

[Offline replay](../../v0_5/experiments/exp_004_crossed_lines/results/Seed-EXP004.html) · [Prospective protocol](../../v0_5/experiments/exp_004_crossed_lines/PROTOCOL.md) · [Reproduction guide](../../v0_5/experiments/exp_004_crossed_lines/README.md)

### [Follow-up · Instinct after memory exchange](../../v0_5/analyses/exp_004_instinct/README.md)

This exploratory check reuses the 120 eligible recipients. With only inherited commands executed from step 513, 118 fed again and 111 survived. The controls retaining their own memories had 117 feeding again and 112 surviving. This comparison preserves the first half of each life. It leaves open how an organism could choose when to rely on memory.

[Explore the v0.1–v0.5 experiment atlas](../SEED_EXPERIMENT_ATLAS.html) · Download the HTML file to read it offline.

## [After the obstacles disappear](../../v0_5/analyses/obstacle_transfer/README.md)

**Exploratory supplement · 2026-12-14.** A detour prompted three checks. In [O48](../../v0_5/analyses/obstacle_transfer/pilot/follow48/README.md), the larva crossed former barrier sites before looping around one. In [G57](../../v0_5/analyses/obstacle_transfer/geometry/RESULTS.md), a recovery turn persisted for one step in open water. Transferring food memories from different layouts changed 55 of 64 paths without a clear preference for avoiding the donor's old barrier site.

[G04](../../v0_5/analyses/obstacle_transfer/g04/RESULTS.md) grew up without barriers. Keeping a newly stored feeding place narrowed the search on average in two groups of 64. Fewer larvae fed again within 64 steps. A separate control showed that the short forward movement on returns contributed to the delay. Whether the organism can learn a shortcut remains open.

[View the paired trajectories, four offline replays and verification instructions](../../v0_5/analyses/obstacle_transfer/README.md)

## Evidence from the shared world

- [Five-larva pilot](../../v0_5/experiments/five_larvae/RESULTS.md) and [foraging review](../../v0_5/experiments/five_larvae/foraging_analysis/RESULTS.md). Peer visibility reduced early captures across the four pairs. Hiding the newly visible peers left the issued command unchanged in all 20 clean pursuit pauses.
- [EXP-002 · First meal](../../v0_5/experiments/exp_002_first_meal/RESULTS.md). With visible peers and random returns, three focal larvae gained survival and three lost it. The same overall survival fraction concealed changes in group membership.
- [Architecture note and comparisons with recent world models](EXP_002_ARCHITECTURE.md). The post hoc review follows one matched history to the next prey award and separates observer interventions from decisions available to the organism.

## Development during a lifetime

The [v0.6 plan](V0_5_CLOSURE.md#boundary-between-v05-and-v06) ties each larva’s visible shape to the body used by the simulator at that step.

**Design direction · 2026-12-12.** The current larvae spend energy and learn with a fixed body. The next question is whether an early meal can also change the body available for a later hunt. Two larvae of the same age could then differ in size, hunger and experience. The feeding–growth relationship is a hypothesis to test. The first implementation tracks elapsed steps and a finite internal energy pool. Growth and changes in body shape remain open.

[EXP-003](../../v0_5/experiments/exp_003_yolk/RESULTS.md) tested 384 solitary lives across 16 matched cases. At a delay of 64 steps, both supplements yielded the same 16 survivors, compared with 10 on the usual reserve. The [replay](../../v0_5/experiments/exp_003_yolk/results/Seed-EXP003.html) includes E14, a separate post hoc intervention on remembered coordinates.

### Five configurable parts of an organism

The table assigns responsibilities for the proposed design. Links point to existing mechanisms. EXP-003 implements separate usable and internal energy stores. `memory.py` names a responsibility currently split across modules.

| Component | Responsibility | Example of a researcher's choice |
| --- | --- | --- |
| [`instinct.py`](../../v0_4/reference/instinct.py) | Inherited responses to local sensory input and hunger | How long a hungry larva follows a lost cue |
| [`development.py`](../../v0_5/experiments/exp_003_yolk/development.py) | Elapsed steps and yolk use in EXP-003. Developmental stage and growth remain proposed. | A fixed body, a shared growth schedule or growth limited by available energy |
| [`energy.py`](../../v0_4/reference/energy.py) | Usable reserve, storage capacity, metabolism and the cost of growth | Change maintenance costs while holding capacity fixed |
| [`embodiment.py`](../../v0_4/seed_model/embodiment.py) | Body geometry, sensory positions and the movement a command produces | Vary body length while keeping prey size fixed in world units |
| `memory.py` and related modules | Experience acquired during one life | Vary [cue associations](../../v0_4/reference/associative_memory.py) independently of [food locations](../../v0_4/reference/spatial_memory.py) |

A researcher should be able to change one layer without rewriting the others and save a versioned profile with units, parameter sources, initial values and rules for change. Each larva carries its own evolving state. Keep prey, the arena and other environmental conditions in a separate world configuration. The controller sees only its permitted sensations and internal signals. An age label in a replay gives the controller no extra information.

For example, increasing storage capacity adds no energy. If capacity doubles while stored energy stays fixed, the fraction available falls by half. A proposed hunger signal is `1 − usable energy / capacity`. Account for maintenance, growth and transfer from yolk separately so internal changes cannot create a false reward or a memory of food at a location.

### Comparing Seed with zebrafish

Start with the transition from [yolk reserves to independent feeding](https://pmc.ncbi.nlm.nih.gov/articles/PMC9574637/). Record first capture, yolk depletion and survival after depletion separately. External feeding can begin while yolk remains. Track time since hatching, [body length and developmental landmarks](https://pmc.ncbi.nlm.nih.gov/articles/PMC3030279/) separately. Keep simulation steps distinct from days after fertilization or hatching until the time scale is calibrated.

**Who eats first and when feeding starts are different questions.** [Hernandez et al. (2018)](https://pubmed.ncbi.nlm.nih.gov/30089231/) varied the age at which food was first provided. When feeding began on days 5, 7, 8 or 9 after fertilization, survival to day 39 was 91%, 91%, 93% and 66%, respectively. They found no difference in length among survivors at day 39. Record the first offer, first ingestion and feeding order separately. Use these observations to test whether any period of tolerance emerges under comparable conditions.

Then compare [hunting maneuvers across stages](https://pmc.ncbi.nlm.nih.gov/articles/PMC3675323/) and [the effect of prior prey experience](https://pmc.ncbi.nlm.nih.gov/articles/PMC7561354/). A useful test would repeat the same early feeding opportunity under three profiles.

| Profile | What the comparison can reveal |
| --- | --- |
| Fixed body | How an early opportunity affects later feeding through the existing pathways |
| Common growth schedule | What changes when all larvae grow on the same timetable |
| Growth funded by each larva's energy budget | Whether individual feeding histories amplify or reverse an early advantage |

Match initial worlds and record who actually ate first. Test acquired associations separately at matched body size, hunger and prey exposure. Compare turns, pauses and captures per opportunity within individuals. Report deaths and missed observations alongside later performance so selective survival stays visible.

Follow the [biological benchmark plan](../v0_3/BIOLOGICAL_BENCHMARK_DIRECTION.md). Distinguish measurements, approximations and experimental interventions. Reserve independent observations for evaluation and report disagreement with the biological reference. Improved hunting with age is an outcome to measure. Specific growth rates and experimental protocols remain open.

See the [proposed scope for Seed 1.0](../PROJECT_EVOLUTION.md#proposed-scope-for-seed-10) for release criteria and the place of migration.

## Research questions selected in November

Patricio Vera closed [v0.4](../v0_4/V0_4_CLOSURE.md) and selected three connected questions for v0.5. The retained organism already acquires experience that can change decisions and realized movement, and sustained autonomous hunting was observed in some individuals. Those achievements are the starting point. The specific performance and evidence limits in the closure remain explicit.

## 1. Counterfactual capacity

Investigate whether an organism-accessible mechanism can use an experienced outcome to estimate what would have happened under a different action in the same event, including hidden environmental influences.

The technical motivation is [Counterfactual World Models: JEPAs That Reason About “What If”](https://www.alphaxiv.org/abs/2611.24778), by Randall Balestriero, Yann LeCun and Kerda Varaku. The candidate idea combines the observed outcome with a factual predictor's difference between alternative and executed actions. Its applicability to Seed, including contact discontinuities and action-dependent disturbances, remains an empirical question. No JEPA integration is presumed. The [November 20 research note](../PROJECT_EVOLUTION.md#2026-11-20---counterfactual-capacity-and-learned-option-value-proposed) preserves the earlier discussion.

Test the capability separately from integration with instinct and memory. Specify organism-accessible inputs and keep simulator state, hidden disturbances and alternate replay outcomes on the observer side unless an explicit sensory mechanism supplies them.

EXP-007B's discarded visible/hidden one-step comparisons were observer interventions. A future organism-level counterfactual mechanism needs its own information and decision pathways.

## 2. Learned value of future options

Investigate whether experience can teach an organism to value actions that preserve useful future possibilities under uncertainty: flexibility, reversibility and delayed commitment.

That valuation should be learned during life. Instinct may provide basic needs and survival pressures; it should not install a fixed preference for preserving options. Distinguish representing alternatives, learning their value, using that value in a choice, and any resulting functional benefit. Counterfactual accuracy alone does not establish learned option value.

## 3. Several organisms and recognition

Extend the work to several organisms and ask what distinctions their experience supports about others. Define the intended recognition claim before testing it: detecting a body, distinguishing an organism from an inert object, responding to contingent behavior, and recognizing a previously encountered individual are different questions.

Use appropriate controls for visibility, contact, shared resources and individual histories as the question requires. Competing for food, moving together, remaining nearby or surviving unequally does not by itself establish recognition. Herd and tribe hypotheses remain questions rather than required outcomes.

## Development approach

Begin with isolated capability assays, then examine organismal integration and individual lifetime use before the relevant population comparisons. This is a sequence for attribution, not a requirement that every capability produce a positive result. Keep potential capacity, opportunity for relevant experience, actual use and functional consequences distinct: identical mechanisms can yield different histories, and some individuals may never use a capacity.

Select concrete mechanisms, controls and finite workloads in separate prospective records. The November direction set the research questions. Each linked experiment records its own design and scope. Feeding-dependent migration retains the separate dependency documented at v0.4 closure.
