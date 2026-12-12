# Seed Model v0.5 — Research direction

**Decision date:** 2026-11-21 (America/Santiago)  
**Update of 2026-12-12.** The five-larva pilot and first-meal experiment have run. Counterfactual reasoning by the organism, learned option value and recognition remain open questions.

## Evidence from the shared world

- [Five-larva pilot](../../v0_5/experiments/five_larvae/RESULTS.md) and [foraging review](../../v0_5/experiments/five_larvae/foraging_analysis/RESULTS.md). Peer visibility reduced early captures across the four pairs. Hiding the newly visible peers left the issued command unchanged in all 20 clean pursuit pauses.
- [EXP-002 · First meal](../../v0_5/experiments/exp_002_first_meal/RESULTS.md). With visible peers and random returns, three focal larvae gained survival and three lost it. The same overall survival fraction concealed changes in group membership.
- [Architecture note and comparisons with recent world models](EXP_002_ARCHITECTURE.md). The post hoc review follows one matched history to the next prey award and separates observer interventions from decisions available to the organism.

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
