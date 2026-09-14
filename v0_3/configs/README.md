# v0.3 configuration space

**Current implementation note:** `seed_model.static_foraging.StaticForagingConfig` provides
code-level S0 engineering values for the static base world, explicit food placements, finite
food yields, metabolic cost, and optional fixed-site reappearance delays. These are not an
experiment protocol or selected scientific parameters. The comparison structure is in the
[scenario comparison plan](../../docs/v0_3/SCENARIO_COMPARISON_PLAN.md).

**Status: DESIGN DRAFT — no configuration files or executable defaults exist.**

This directory will hold future version-owned configuration records. The canonical rationale,
hypotheses, and open questions remain in [docs/v0_3](../../docs/v0_3/README.md); this
directory must reference that record rather than duplicate scientific claims.

Expected configurable dimensions include the declared instinct family and its local inputs;
the environmental stability, change, and resource conditions; memory content, capacity,
persistence, retrieval, update, discard, and consolidation rules; what resets between lives;
and separately measured storage, query, and update costs. The organism's available signals,
action authority, comparison tolerance, and provenance/seed contracts will also need explicit
configuration.

`seed_model.associative_memory.DEFAULT_ASSOCIATIVE_CONFIG` is the documented first engineering
configuration: capacity 16, four ordered pools per eye, eight distance bins, twelve bearing bins,
eight width bins, four energy/action-forward bins, learning rate 0.5, trace horizon 3, trace decay
0.5, and retention age 12 transitions. It is not a selected experimental setting or a sweep.

Open decisions include which dimensions define a comparable memory family, what information
the organism may retrieve, which costs are modeled, and which initial reference implementation
is appropriate. No values, thresholds, budgets, or protocols are set here.
