# Seed Model: timeline of questions, evidence and decisions

**Compiled:** 2026-11-04 (America/Santiago)  
**Evidence snapshot:** `9a3ed816dd99b5035780048a3687b2d78399423a`  
**Status:** retrospective synthesis with links to dated records. This is not a
new preregistration, experimental result or claim of scientific priority.

This timeline explains why the project changed. It preserves the distinction
between an early ambition, an implemented mechanism, a measured result and a
future capability. The [evolution record](PROJECT_EVOLUTION.md) retains the
longer accounts and historical qualifications.

## From one eye to five larvae

**July–December 2026** · [Download the interactive atlas](https://github.com/patriciomvera/seed-model/raw/refs/heads/main/docs/SEED_EXPERIMENT_ATLAS.html) · [Browse the version records](README.md#version-records)

<picture>
  <source media="(max-width: 740px)" srcset="figures/timeline-mobile.svg">
  <img src="figures/timeline.svg" width="100%" alt="July to December 2026. Seed Model progressed from a single eye predicting its next view to foraging, returning to a feeding site, learning when to turn away from obstacles and adapting after a memory exchange.">
</picture>

Each version added a new question. The experiments used different worlds and time limits, so read the comparisons within each study. The drawings illustrate the tasks. The [atlas](SEED_EXPERIMENT_ATLAS.html) includes 37 milestones, corrections, setbacks and recorded paths. Download it and open it locally in a browser.

### v0.1 · Seeing · July

**What changes when I move?** A single eye sampled distances along 64 rays. In unfamiliar layouts, a predictor that knew the agent’s movement reduced error by 61% relative to copying the last view. The predicted ordering of difficulty held only in part. [Read the first results](V0_1_CLOSING.md).

### v0.2 · Feeding · July–August

**What makes movement worth the energy?** Two eyes, a limited energy reserve and inherited responses let the organism approach prey. In the instinct-only study, 24 of 40 lives reached step 192. Sixteen included more than one meal. Small obstacles could also trigger an approach. [Inspect the feeding study](../v0_2/README.md#descriptive-behavioural-results).

### v0.3 · Remembering · September–October

**Can a meal guide the next search?** The larva could store the place where it gained energy and steer back to it. Adding that memory and return rule to local associations raised mean energy reserves in all 64 static cases. Both groups survived to step 512 in every case. [Compare the four conditions](../v0_3/experiments/exp_003_s0_navigation/REPORT.md).

### v0.4 · Choosing · October–November

**Food or obstacle?** The same impulse to approach could lead to a meal or a costly collision. In controlled trials, approach rates rose from 75.6% to 95.3% for a color paired with capture and fell from 73.8% to 46.5% for a color paired with costly contact. Disabling associative learning left both rates unchanged.

In one recorded encounter at step 37, the learned association tipped the decision from approaching to turning. This was a response to a visual cue. Whether the larva could generalize to unfamiliar obstacles remains open. The evidence is exploratory because two evaluation cases shared random streams with engineering probes. [See the experiment and its audit](../v0_4/experiments/exp_006_feeding_conditioning/RESULTS.md).

### v0.5 · Readapting · December

**How much can one remembered place change?** After [five larvae competed for two prey](../v0_5/experiments/five_larvae/RESULTS.md), a separate study followed solitary larvae. In a post hoc replay of [case E14](v0_5/V05_OBS_001_MEMORY_AND_ACTION.md), replacing only the remembered coordinates reversed the turn at step 27. The original larva exhausted its reserves at step 398. Its copy survived to step 1,024. In E00, different memories produced identical paths.

**Could they adapt to each other’s memories?** In [Crossed lines](../v0_5/experiments/exp_004_crossed_lines/RESULTS.md), larvae exchanged memories between vertical and horizontal feeding environments while staying in their own worlds. Of 120 recipients, 99 met the recovery criteria after the exchange, compared with 108 when they kept their own memories.

---

## The continuing question

A useful retrospective formulation is:

**What can a minimal embodied organism distinguish, anticipate and do using
its own limited perception, internal state and acquired experience?**

This sentence organizes the history; it is not presented as the verbatim
hypothesis of every version. The original empirical question concerned
action-conditioned perceptual prediction. Later work developed behavioral
persistence, feeding and shared-world interaction. These are related research
tracks whose connections still need to be tested.

Lexical Consensus supplied the predecessor question about learning under
inherited perceptual geometry. Seed extended the investigation to an organism
acting through a partial sensor. The subsequent sequence was shaped by what
the implemented organisms could and could not do.

## Dated timeline

Dates below link to source records. Date ranges describe a development period,
not one continuous preregistered experiment. Hypotheses and endpoints remain
those of the original studies.

| Date / record | Question or constraint | Recorded response and status |
| --- | --- | --- |
| [2026-07-03 — initial direction](https://github.com/patriciomvera/seed-model/blob/3d7b91dd4bb552b4505e40c7c2dfc2c4f9fc1e37/PROTOCOL.md) | How does a passive perceiver become a situated agent, and what would make a first functional model worth sharing? | The program separated policy, motivation and speculative ambition from empirical claims. The accompanying [ethological framing](https://github.com/patriciomvera/seed-model/blob/395b460510426223f9fc8ff78c9f80a3aab68397/FRAMING.md) connected inherited structure and experience. **Conceptual direction.** |
| [2026-07-06–07 — locality and emergence](https://github.com/patriciomvera/seed-model/blob/cd7e6f45437ed784cba331c9f24706684e703f2a/PROTOCOL.md) | How could a later collective pattern be distinguished from a globally prescribed outcome or from individual learning? | The record explicitly separated emergence from interacting rules and emergence through learning, discussed boids, and required local instinct rules. Shared inheritance was subsequently distinguished from acquired consensus. **Design constraints and interpretation, before collective experiments.** |
| [2026-07-14–19 — v0.1 predictor and closure](https://github.com/patriciomvera/seed-model/blob/9a3ed816dd99b5035780048a3687b2d78399423a/docs/V0_1_CLOSING.md) | Can an agent predict the perceptual consequences of its actions in unfamiliar static layouts? | Action-conditioned prediction generalized. The registered ordering was only partly supported; absolute prediction difficulty and the utility of action information diverged. Sensor-specific effects were also bounded. **Completed evidence with a partial hypothesis verdict.** |
| 2026-07-23 — Conway analogy | Seed was compared to an expanded Game of Life when discussing its public presentation. | This was a conceptual analogy, not an experimental result. Source: prior conversation, retrieved on 2026-11-04. |
| [2026-07-25–08-15 — binocular perception and adaptation](https://github.com/patriciomvera/seed-model/blob/bedb95cd6cbe7be250ec76c8adfa91a9a44d3058/v0_2/README.md) | How do morphology, fresh experience and autonomous environmental change affect prediction? | v0.2 added the binocular body and online adaptation work. Exploratory accommodation did not deliver the intended error reduction and exposed limitations in the perception pipeline. **Implemented and scoped results; not demonstrated general adaptation.** |
| [2026-08-30–31 — innate foraging baseline](https://github.com/patriciomvera/seed-model/blob/bedb95cd6cbe7be250ec76c8adfa91a9a44d3058/v0_2/README.md) | What makes movement useful for an organism with finite energy? | Explicit local survival dispositions organized avoidance, approach, persistence and exploration. The registered closure campaign established an engineering baseline. **v0.2 closed; not a population-level biological validation.** |
| [2026-09-14–20 — memory, orientation and food-place use](https://github.com/patriciomvera/seed-model/blob/9a3ed816dd99b5035780048a3687b2d78399423a/docs/v0_3/V0_3_CLOSURE.md) | Does acquired experience improve on a competent instinct, and can an organism re-encounter useful places? | v0.3 evaluated bounded associations, bodily orientation and an acquired food-place anchor with installed return. Early local-memory benefits were unresolved; the spatial package improved reserve in specified settings. **Mixed evidence; storage and steering were not isolated.** |
| [2026-09-21 — biological benchmark direction](https://github.com/patriciomvera/seed-model/blob/f633e411303ce9838a2bed49dc86dc256af0e365/docs/v0_3/BIOLOGICAL_BENCHMARK_DIRECTION.md) | Which external behaviors could guide component development and make comparisons meaningful? | Larval zebrafish feeding and hunting became an explicit reference family. Configurable organism/environment profiles and externally grounded tasks were connected to the v1.0 horizon. **Benchmark direction; no claim of benchmark completion.** |
| [Late September–2026-10-10 — moving prey and v0.3 closure](https://github.com/patriciomvera/seed-model/blob/bafd622500409bb945efdc6091950fa4184fd5af/docs/v0_3/V0_3_CLOSURE.md) | Do guidance and learned action alternatives improve hunting-related performance? | The local-plus-spatial reference package had scoped benefits. Tested guidance was unfavorable and the intended relative-action learning advantage remained unestablished. Food/non-food discrimination stayed open. **v0.3 development closed with explicit unresolved capabilities.** |
| [2026-10-10–11 — shared-world extension and correction](https://github.com/patriciomvera/seed-model/blob/9a3ed816dd99b5035780048a3687b2d78399423a/docs/v0_4/README.md) | What changes when two instances of the reference organism share space/resources and can see each other? | v0.4 introduced matched solitary and paired conditions. A simplified initial implementation was identified and preserved separately; a corrected inherited implementation received a fresh pilot. **The correction is part of the history, not hidden by the later run.** |
| [2026-10-11–12 — trajectories and individual outcomes](https://github.com/patriciomvera/seed-model/blob/9a3ed816dd99b5035780048a3687b2d78399423a/docs/v0_4/V04_OBS_001_JOINT_MOVEMENT.md) | What explains apparent joint movement and unequal outcomes under shared individual rules? | Playback prompted exploratory observations of apparent accompaniment and [differential feeding/survival](https://github.com/patriciomvera/seed-model/blob/9a3ed816dd99b5035780048a3687b2d78399423a/docs/v0_4/V04_OBS_002_DIFFERENTIAL_SURVIVAL.md). The separate reserve evaluation found an unfavorable visibility contrast. **Exploratory patterns do not establish coordination, rank or intentions.** |
| [2026-10-12 — migration and the modular laboratory](https://github.com/patriciomvera/seed-model/blob/fd546389f123eb2dbb8b29f94eda31f47c77a145/docs/PROJECT_EVOLUTION.md) | How could the organism support new questions and experiments beyond the initial setting? | Migration was proposed as a later v0.4 study. Organism, configurable environment and experiment were distinguished as reusable responsibilities, with community contributions in the Seed 1.0 direction. **Product/research horizon, not delivered migration or a plugin platform.** |
| [2026-10-12–17 — feeding discrimination becomes concrete](https://github.com/patriciomvera/seed-model/blob/9a3ed816dd99b5035780048a3687b2d78399423a/docs/v0_4/README.md) | Why do organisms repeatedly approach inert obstacles, and can consequences or visible cues help? | Food-value/obstacle, contact-cost and color-association comparisons were completed. They did not establish effective learned recognition. Playback also exposed [persistent pair blocking](https://github.com/patriciomvera/seed-model/blob/9a3ed816dd99b5035780048a3687b2d78399423a/docs/v0_4/V04_OBS_003_PAIR_BLOCKING.md). **The next question arose from observed limitations and implementation boundaries.** |
| [2026-10-18 — learning authority and feeding closure](https://github.com/patriciomvera/seed-model/blob/9a3ed816dd99b5035780048a3687b2d78399423a/docs/v0_4/FEEDING_CONDITIONING_PREREGISTRATION.md) | Can favorable and unfavorable experience change behavior while preserving autonomous feeding? | The author made functional feeding a prerequisite for feeding-dependent migration. A [conditioning literature note](https://github.com/patriciomvera/seed-model/blob/e179895539cf599763807b7a29c2abbe3c214482/docs/v0_4/LEARNING_AUTHORITY_AND_ZEBRAFISH_NOTE.md) supports the comparison. **Design registered; executable protocol and numerical acceptance criteria still pending.** |
| [2026-11-04 — ABM historical positioning](https://www.santafe.edu/abm) | How should the established research trajectory be located within a broader scientific tradition? | Discussion of Santa Fe's ABM history connected Seed with individual-based modeling, artificial life and resource-dependent agents such as Sugarscape. **External context and candidate related work; no experiment, architecture change or feeding-gate waiver follows from this discussion.** |
| [2026-11-20 — counterfactual capacity and future options](PROJECT_EVOLUTION.md) | Can an organism equipped with counterfactual estimation learn from experience to preserve viable future actions, without an innate option-value policy? | Discussion prompted by [Balestriero, LeCun and Varaku's counterfactual world-model paper](https://arxiv.org/abs/2611.24778). Perturbations and unequal histories are part of life, not artifacts to suppress. Candidate mechanism only; no implemented integration, evidence, protocol change or commitment to the next version. **Proposed future hypothesis.** |

The final row records the date of this project's discussion, not the publication
date of the Santa Fe feature or the first appearance of ABM ideas. The July
records already contain collective-emergence references.

## Continuity includes changes of course

Three distinctions keep this history accurate.

**The development order changed.** The original roadmap's version numbers did
not predict the exact contents of later releases. Lexical-tier transfer and
learned self/world individuation remain open. The
[original-versus-implemented account](PROJECT_EVOLUTION.md#original-horizon-and-actual-development)
records that difference rather than rewriting the original plan.

**Prediction and behavioral control are not one completed integration.**
Earlier versions tested a frozen encoder and learned latent prediction. The
v0.4 behavioral reference uses the inherited geometric controller, bounded
associations, recovery, orientation and spatial state, with later declared color
extensions. It does not integrate every earlier predictor or every v0.3 action
variant. Combining these tracks remains a research question.

**Unexpected and unfavorable findings changed priorities.** Weak local-memory
effects, unfavorable guidance, implementation corrections, recurrent obstacle
approaches and pair blocking are part of the causal account. Their preservation
makes the subsequent choices understandable. A later useful pattern cannot
retroactively turn an earlier null or unfavorable result into support.

## How external ideas enter the project

| Recorded encounter | Role of the external idea | What the record supports |
| --- | --- | --- |
| July: ethology, limited sensory access, inherited structure, boids and world-model comparisons | Early motivation, architectural analogy and interpretation rules. | External influences were present from the outset. The early positioning text records intentions; its broad novelty or biological assertions are not adopted here as verified conclusions. |
| September: larval zebrafish behavior and computational hunting studies | A family of external behavioral comparisons for an existing feeding problem. | The choice follows the implemented memory/navigation studies and precedes later v0.4 conditioning discussion. It is not evidence that Seed already reproduces a larva. |
| October: appetitive and aversive conditioning studies | Operational guidance for asking whether experience changes later choices in both directions. | The selector restriction and feeding problem were already visible. The literature helps specify a test; it does not supply a positive Seed result. |
| November: the Santa Fe ABM history | Broader terminology, historical relatives and possible comparisons. | The modular-laboratory direction was documented on September 21 and October 12. This reading strengthens positioning without originating that direction. |

This provenance can show when an idea was recorded in Seed and what it was used
for. It does not establish that Seed invented the idea, that no other project
used it, or that a private repository record proves public scientific priority.
Novelty must be assessed against the relevant literature and results.

## Current continuation point

At the evidence snapshot above, v0.4 remains open. The immediate planned work is
to turn the feeding/conditioning design registration into one bounded executable
comparison, committing the intervention, controls, sample, metrics and numerical
criteria before evaluation. Migration remains conditional on functional feeding,
with shared-world blocking requiring its own compatibility check for group work.

A new paper may inform that implementation or motivate a later question. Record
its role before changing the experiment. A recognizable pattern, a fashionable
term and an implemented causal mechanism are different kinds of evidence.

## Maintaining this timeline

For each future addition, record:

1. The dated question or observed limitation and a link to the existing evidence.
2. The decision taken, alternatives deferred, and what changed in scope or code.
3. The role of external work: inspiration, implementation method, comparison,
   interpretation, or a later connection.
4. The status: proposed, implemented, evaluated, inconclusive, superseded or
   closed, with a pinned report/commit when available.
5. What remains unestablished and which next step follows.

Keep previous versions and append amendments when later evidence changes the
interpretation. Label retrospective reconstructions as such; do not invent an
exact first-discovery date when the record only supports a date range.

**Date convention:** explicit decision dates are preserved; commit timestamps
are interpreted in America/Santiago when needed. The learning-authority note's
header says October 19, while its commit is October 19 at 00:10 UTC, October 18
locally. The feeding decision is explicitly dated October 18. Both records are
preserved without rewriting their headers.

## 2026-11-08 supplement - EXP-006 executed; prospective validity failed

The [fixed solitary feeding/conditioning comparison](../v0_4/experiments/exp_006_feeding_conditioning/RESULTS.md)
turned the registered feeding dependency into one executable intervention and
matched controls. Freeze 2f4631c4e272e838bd6068b9b3c76355548b4479 preceded the
local 32-bundle collection. All 96 arm records are retained and mechanically valid.

The [procedural audit](../v0_4/experiments/exp_006_feeding_conditioning/PROVENANCE_AUDIT.md)
records that engineering and final probe streams overlapped for cases 000/001,
although autonomous streams remained disjoint. It was committed before aggregate
analysis. Conditioning estimates therefore remain exploratory and the evidence
gate fails; the feeding prerequisite remains open and migration blocked.
The run was not rescued by reseeding, exclusion, extension or resealing.
No new external biological claim or algorithm sweep is introduced. See the report
for every numerical result, negative/inconclusive findings and playback limits.

## 2026-11-20 supplement - Counterfactual capability remains a future hypothesis

Following the [November 18 paper](https://arxiv.org/abs/2611.24778), the author identified counterfactual estimation as a possible *inherited capability*, not an installed strategy. Individual experience may or may not lead an organism to use that capability, and the value of preserving future actions should be learned rather than hard-coded. Perturbations and asymmetric experience are part of the research subject; estimator errors in contact and reactive settings still require explicit measurement. The [evolution note](PROJECT_EVOLUTION.md) records candidate tests and boundaries. No v0.4 protocol, instinct, code, results or immediate continuation point changes.

## 2026-11-20 supplement - Isolated mechanisms before testing herds or tribes

The author clarified a prospective design rule: test candidate capacities
independently of instinct and memory first, then test organismal access and
individual lifetime use with matched controls, and only afterward ask what
happens when more organisms interact. Different histories need not yield the
same learned behavior. A herd-like movement pattern and a tribe-like,
history-dependent social organization require **different operational
definitions and null models**; neither is to be installed as a rule or presumed
to emerge. The [dated evolution addendum](PROJECT_EVOLUTION.md#2026-11-20---isolate-capabilities-before-testing-collective-organization-follow-up)
specifies the levels and evidential cautions. This is a future research
direction, not a modification of the ongoing v0.4 experiment or its records.

## 2026-11-20 supplement - Agent-native scientific exchange as a prospective site capability

The author shared
[*A Society of AI Scientists*](https://www.alphaxiv.org/abs/2611.society-ai-scientists)
as an external reference for Seed's future open research infrastructure.
The relevant idea is an agent-accessible exchange of **reproducible, versioned
experimental evidence**, not autonomous publication volume or a new result about
Seed organisms. The [evolution note](PROJECT_EVOLUTION.md) distinguishes
**research agents interacting with the laboratory** from **artificial
organisms inside the experiments**, and records possible read-only manifests,
replay assets, provenance, submissions and review controls.
This remains a proposed infrastructure capability connected to
[website planning issue #2](https://github.com/patriciomvera/seed-model/issues/2),
not a deployment, new permission grant, or change to the v0.4 protocol.

## 2026-11-21 supplement — v0.4 closure candidate under review

The [closure candidate](v0_4/V0_4_CLOSURE_CANDIDATE.md) reconciles the executed
comparisons through EXP-007B and records the retained reference, the rejected
recovery change, and the review limits. The [local evidence review](v0_4/review_2026_11_21/REVIEW.md)
records artifact availability and playback checks. Functional feeding remains
unresolved and feeding-dependent migration remains blocked. The phase scope
decision remains with the author.

## 2026-11-21 supplement — Author closes v0.4 and opens v0.5 planning

Patricio Vera explicitly approved the [v0.4 development-stage closure](v0_4/V0_4_CLOSURE.md) after the review package and feeding-language clarification. The achieved pathway from acquired experience to changed decisions and physical movement, together with observed autonomous hunting, is recorded as a substantive result. The unmet combined feeding criterion and prospective conditioning limitation retain their narrow meaning and original evidence; feeding-dependent migration remains a separate blocked dependency.

The author assigns counterfactual capacity, learned valuation of future action options and recognition-related interactions among several organisms to [v0.5 planning](v0_5/README.md). Test isolated capacities before integration, preserve the distinction between potential and lifetime use, and define recognition before interpreting group behavior. This dated decision supersedes the candidate's under-review phase status without changing prior protocols, results or seals.

## 2026-12-12 supplement — Development and a proposed scope for Seed 1.0

Could an early meal change the body used in the next hunt? The [first-meal comparison](https://github.com/patriciomvera/seed-model/blob/4b5315f5182a8721714a50542b3fa022a3a6b4e5/v0_5/experiments/exp_002_first_meal/RESULTS.md) held body dimensions fixed. The [new design direction](v0_5/README.md#development-during-a-lifetime) separates age, physiological development and acquired experience. Zebrafish studies guide the choice of stages and measures. The next proposed comparison starts with the transition to independent feeding. Growth linked to nutrition remains untested in Seed.

The [proposed 1.0 criteria](PROJECT_EVOLUTION.md#proposed-scope-for-seed-10) focus on another researcher reproducing, changing and sharing a study. Migration remains a separate conditional extension. This entry records a design decision and a release proposal. It changes no organism, protocol or result.

## 2026-12-12 supplement — EXP-003 tested internal reserves in isolation

The [prospective protocol](../v0_5/experiments/exp_003_yolk/PROTOCOL.md) separated an extra energy budget from its delivery. The [384 planned lives and separate E14 follow-up](../v0_5/experiments/exp_003_yolk/RESULTS.md) establish a simulation result for a fixed body. The biological literature motivated varying access time. Neither age in biological days nor growth was calibrated.

## 2026-12-12 supplement — V05-OBS-001, memory and action

Why did nearly identical paths sometimes separate? Patricio Vera’s playback observation prompted a [post hoc audit of remembered locations](v0_5/V05_OBS_001_MEMORY_AND_ACTION.md). The original EXP-003 cases were reused. All 22 coordinate copies in the selected return pairs reproduced the other run’s next movement. One changed survival. E00 shows that different stored places can also coexist with identical actions. The frequency of these effects in fresh cases remains open.

## 2026-12-14 supplement — What persists after an obstacle disappears?

A loop in [O48](../v0_5/analyses/obstacle_transfer/pilot/follow48/README.md) suggested a larva might remember an obstacle. Replaying the path revealed that it had already crossed the old site. In the [triangle and row comparison](../v0_5/analyses/obstacle_transfer/geometry/RESULTS.md), transferring food memories changed 55 of 64 paths, with little consistent evidence of avoidance. In a separate G57 replay, canceling one pending recovery turn shortened life by 448 steps.

The clear-water control raised another question. Did a narrower search help a larva reach food sooner? In [G04](../v0_5/analyses/obstacle_transfer/README.md), keeping a feeding place delayed the next catch by 37 steps. Across 64 fresh starts, 45 fed again within 64 moves with the place and 62 after removing it once. Keeping the place while changing the forward advance on returns raised the count to 59. The [exploratory supplement](../v0_5/analyses/obstacle_transfer/README.md#watch-the-four-replays-offline) includes all four offline replays.

## 2026-12-14 · Closing v0.5 with the memory relay

In [EXP-005](../v0_5/experiments/exp_005_memory_relay/RESULTS.md) an experimenter copied feeding records from A to B and from B to C. Changing A’s exposure to obstacles changed a command in C in 55 of 64 matched sets. A separate replication changed the remembered coordinates in 86 eligible up-front recipients. Two gained survival and one lost it.

The [L3-035 close-up](../v0_5/experiments/exp_005_memory_relay/README.md) isolates two successive turns. The new viewers draw the fixed body from the simulation. The [v0.5 closure](v0_5/V0_5_CLOSURE.md) carries that requirement into v0.6, when development may change the body used for the next hunt.
