# Scenario comparison plan

**Status: DESIGN DRAFT — comparison structure only; no scientific experiment or result.**

This document organizes future environment and memory comparisons. The canonical hypotheses remain in [the v0.3 design record](README.md), and the causal boundary remains in the [experience-memory-decision contract](EXPERIENCE_MEMORY_DECISION_CONTRACT.md).

**2026-09-21 forward-looking note.** The [biological benchmark direction](BIOLOGICAL_BENCHMARK_DIRECTION.md)
adds larval zebrafish behavioral references and a separate computational comparator to guide
future question selection. S0–S3 remain the same scenario definitions; no biological benchmark
protocol, acceptance criterion, or EXP-005 design is selected here.

## Planned scenario progression

| Scenario | World behavior | Implementation status |
|---|---|---|
| S0 | Stationary food at fixed sites; only the agent moves. When enabled, a consumed source reappears at the same site after an explicit delay. | Implemented as static engineering infrastructure. |
| S1 | Food appears at randomly selected locations and remains stationary while available. Random appearance is not teleportation during pursuit. | Pending. |
| S2 | Moving food that must be captured. | Pending. |
| S3 | Moving food together with moving non-food distractors. | Pending. |

Energy yield and availability are independent dimensions in every scenario. Uniform food is the initial S0 engineering reference. Low-yield abundant and high-yield rare food is a joint world condition, not another scenario and not a predicted universal preference. Abundance must name its mechanism—initial count, density, deterministic reappearance interval, or another declared mechanism—because these are not interchangeable. Every condition must record total supplied energy rather than silently treating changed supply as changed food quality.

Future comparisons must separate yield-only, availability-only, and combined changes. If cues are introduced for yield, their visibility and capture difficulty must be controlled independently of the cue-to-yield association.

## Requirements for later causal comparisons

**2026-09-21 EXP-005 evidence note.** EXP-005 used an opt-in small moving-prey implementation
while preserving the S0--S3 definitions above. Its frozen comparison supports utility of the
evaluated local-plus-spatial package in that world; it does not convert this plan into biological
validation or settle the pending S2/S3 design questions.

- Compare memory conditions within the same world condition while holding body, sensors, instinct, initial resources, action authority, and unrelated learning components constant unless declared as the intervention.
- Use a matched memory-disabled condition within the eventual decision mechanism. Changing both selector and memory cannot isolate a memory effect.
- Keep memory architecture, capacity, computational work, and simulated-energy cost distinct. Declare budget matching; equal entry counts are not necessarily equal resources.
- Use independent replicated lifetimes and controlled reproducible environment realizations. A shared seed alone does not ensure matching external randomness when controllers consume RNG differently.
- Separate configuration selection from held-out evaluation. Transitions within one life are not independent organisms.
- Study interactions after simpler contrasts. One-factor changes aid diagnosis but do not prove factors act independently.

An eventual report should show outcomes by world and memory configuration; independent replicate counts and uncertainty; survival, first and repeated captures, time and energy costs, and memory resource use. It must distinguish encounter opportunity, choices among available alternatives, and consumption totals. Frequent consumption of abundant food alone is not evidence of preference; repeated feeding at a respawn site is not evidence of learned navigation.

The first bounded associative candidate and its matched disabled controller are now engineering
infrastructure for a later S0 comparison. Their approach-only authority and storage rule are
specified in the [experience-memory-decision contract](EXPERIENCE_MEMORY_DECISION_CONTRACT.md).
Multiple memory families and configurations remain the comparison target. No preference for high
yield, inference of memory use from survival, or 100% engineering success criterion is prescribed
here.
