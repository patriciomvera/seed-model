# Seed Model v0.3 — instinct and limited memory

**Status: development stage CLOSED — 2026-10-10.**

The [canonical closure record](../docs/v0_3/V0_3_CLOSURE.md) consolidates earlier
experiments, central EXP-005/006 moving-prey evidence, supplementary EXP-007 with
provenance limits, and the immutable EXP-005 reference organism. Positive package
effects do not establish learned hunting or biological equivalence.

v0.3 studied the design space of explicit instinct and limited acquired memory. Its
central question remains how memory utility changes with innate dispositions and environment,
once costs are declared. Historical v0.1 and v0.2 records remain intact.

## Implemented technical foundation

[`seed_model/`](seed_model/README.md) is now an executable, independently installable package.
It ports the v0.2 body geometry, collision, binocular rays, rendering, local survival ROM, and
minimal bodily energy/food-contact lifecycle required for subsequent work. It now includes a
bounded tabular associative candidate, matched disabled controller, ideal newborn-relative
orientation, bounded recovery, and one-anchor spatial return/search package. It does not include
the inherited neural predictor/integrator, a real encoder validation, or a general campaign platform.

The package implements `full_strip_v1` pixel preprocessing: full-strip bicubic resize to
224×224, disabled centre crop, RGB conversion, rescaling, and inherited Bit normalization.
It is compared with an independently configured historical processor using synthetic inputs.
Real encoder and latent-lineage validation remain pending; no weights are downloaded by its
checks.

## Working hypotheses

The canonical record lists the provisional candidates V03-H1 through V03-H4. They remain design
objects, not a preregistration or authorization for experiments. Read the foundations and open
decisions in [the canonical v0.3 design record](../docs/v0_3/README.md).

The concrete proposed boundary from experience through bounded memory to action selection is in
the [experience-memory-decision contract](../docs/v0_3/EXPERIENCE_MEMORY_DECISION_CONTRACT.md).
It specifies the implemented associative mechanism, its restricted authority, and open science.

The static S0 foraging transition is now implemented as engineering infrastructure: visible,
non-colliding food, contact/consumption, additive capped energy, and optional deterministic
fixed-site reappearance. See the [scenario comparison plan](../docs/v0_3/SCENARIO_COMPARISON_PLAN.md).
S1–S3 remain pending. EXP-003 and EXP-004 are completed bounded S0 evaluations; their findings are synthesized in [the architecture and observed behavior record](../docs/v0_3/ARCHITECTURE_AND_OBSERVED_BEHAVIOR.md).

From EXP-005 planning onward, the dated [biological benchmark direction](../docs/v0_3/BIOLOGICAL_BENCHMARK_DIRECTION.md)
guides external behavioral references while retaining this architecture as the development
foundation. It does not make the completed S0 evaluations biological validation.

## Directory index

| Directory | Role |
|---|---|
| [`seed_model/`](seed_model/README.md) | Implemented version-owned embodied foundation and provenance inventory. |
| [`configs/`](configs/README.md) | Future memory and experiment configuration decisions. |
| [`experiments/`](experiments/README.md) | Historical S0 and moving-prey experiments; central EXP-005/006 and separately qualified EXP-007 archive. |
| [`tests/`](tests/README.md) | Engineering inheritance checks only. |
| [`tools/`](tools/README.md) | Reserved utility directory; experiment-owned runners are under experiments/. |

## Reading path

Start with the [closure](../docs/v0_3/V0_3_CLOSURE.md) and [canonical design record](../docs/v0_3/README.md), then the [v0.2 closeout](../v0_2/README.md), the [instinct design law](../docs/INSTINCT.md), the [food-memory result](../docs/results/v0_02/V0_2_PHASE_3F_ENERGY_FORAGING_FOOD_MEMORY_RESULT.md), and the [innate-foraging closure](../docs/results/v0_02/V0_2_PHASE_3F_INNATE_FORAGING_COLAB_CLOSURE.md).

EXP-004 is a separate completed 64-case, three-condition, three-arm S0 evaluation of response
to swapped fixed-source food yields across 1,024-transition continuous lives. Its protocol,
payload, analysis, figures, and limitations are in
[`experiments/exp_004_s0_food_value_response/`](experiments/exp_004_s0_food_value_response/README.md).
