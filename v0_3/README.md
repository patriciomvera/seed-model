# Seed Model v0.3 — instinct and limited memory

**Status: DESIGN DRAFT — hypotheses provisional; no experiments implemented or executed; no results.**

v0.3 reserves the next Seed Model design space: an embodied organism with explicit instinct
and limited acquired memory, evaluated in relation to the conditions of its environment. Its
central question is: **how does the utility of different memory configurations change with an
organism's innate dispositions and its environment, once their costs are considered?**

This is a documentation and directory skeleton. It neither chooses a memory architecture nor
defines an executable decision rule, experiment, campaign, metric, threshold, sample size, or
budget. Historical v0.1 and v0.2 records remain unchanged.

## Scope

The design will distinguish instinct from acquired memory, acquisition from retention, and
retention from behavioral use. Memory is useful only if it serves a function in the organism's
life under specified conditions and costs. A short life alone does not determine how much the
organism should remember. Researcher logs and observer sidecars are not organism-accessible
memory.

The scope is limited to planning a comparable study of bounded memory, instinct, and
environment. Social interaction, reproduction, new senses, and 3D remain future horizons;
they are not implementation work in this version draft.

## Working hypotheses

The canonical record lists four candidates: behavioral utility of experience (V03-H1),
capacity and performance (V03-H2), persistence under stability and change (V03-H3), and the
instinct–memory–environment interaction (V03-H4). They are provisional, falsifiable design
objects rather than a frozen preregistration. Read their foundations, support and contradiction
conditions in [the canonical v0.3 design record](../docs/v0_3/README.md).

## Directory index

| Directory | Role |
|---|---|
| [`seed_model/`](seed_model/README.md) | Reserved future code boundary and v0.2 reuse inventory; no executable package exists. |
| [`configs/`](configs/README.md) | Planned configurable dimensions and unresolved decisions. |
| [`experiments/`](experiments/README.md) | Reserved for future designs; no experiments are designed or runnable. |
| [`tests/`](tests/README.md) | Future validation responsibilities; no document-only tests are created. |
| [`tools/`](tools/README.md) | Reserved future utilities; no runner exists. |

## Reading path

Start with the [canonical design record](../docs/v0_3/README.md), then inspect the [v0.2
closeout](../v0_2/README.md), the [instinct design law](../docs/INSTINCT.md), and the
[food-memory result](../docs/V0_2_PHASE_3F_ENERGY_FORAGING_FOOD_MEMORY_RESULT.md). The
v0.2 innate-foraging closure is a comparison baseline, not the v0.3 motor policy.
