# V0.2 — Phase 3-F innate foraging: **closure-campaign contract**

**Identity:** `swm-p3f-0.4-innate-foraging-colab-closure-v1`
**Marker:** `PHASE_3F_INNATE_FORAGING_CLOSURE_CAMPAIGN` · **Verdict:** `null` ·
**Acceptance threshold:** the three-of-five rule below, fixed here before any replicate runs.

| Hash | Value |
|---|---|
| Specification | `4473409d444d2d8776fdb0632f3760291456c73d142e3aa24ab1fbef4113fc41` |
| Seed registry | `c0d60f865ab8cb7f7b7145fc6dc73e8da155d4e309af96fe6300e71c9bd1d48f` |
| Frozen configuration | `bea1c7b7f8197084d421e8570d901ed4460ac7e5717867210f7167505c4f062e` |
| Instinct manifest | `903942e9c7c833d3d5b8404e5b81fb074da3fe3d182f3db4e18ae28d67d394ec` |
| Settings | `5c4275b15f591d77843f4d7cd385e592d85c9c3a61e7ca995fafdf0ce9177c97` |
| Replay schema | `swm-p3f-replay-1.0` |

This is the **one** design document for this campaign. It does not amend
[`INSTINCT.md`](../../INSTINCT.md), the
[innate-foraging result](V0_2_PHASE_3F_INNATE_FORAGING_RESULT.md), or any Phase 3-F record
above it; those remain authoritative and this contract summarizes them.

---

## 1. What runs

Exactly this, and nothing may be added to it from a command line:

* **five registered replicates**: `0, 1, 2, 3, 4`;
* **eight bouts per replicate**, the registered `INNATE_EPISODES`;
* **forty bouts total**;
* **one process per replicate**;
* the **real frozen encoder** (guarded `Phase3FEncoder` over DINOv2-small);
* the **existing innate-foraging organism** (`seed_world/phase3f_innate.py`);
* the **existing continuing-life food contract** (`HORIZON` or `STARVED`).

The local probe answered whether the v0.2 survival ROM works at all, on one seed. This
campaign asks the only question that seed could not: whether the **same registered ROM**
behaves the same way across **five organisms fixed in advance**.

## 2. The seed contract

**Replicate 0 is the local reference.** It reuses the registered `INNATE_SEED` bundle, so it
faces the local probe's exact source schedule and stays recognizable as the local-reference
reproduction. It is *declared*, not derived.

**Replicates 1–4 are derived before execution**, from a stable namespaced SHA-256 convention:

```
seed(domain, replicate) = int(SHA256("swm-p3f-0.4-innate-foraging-colab-closure-v1|<domain>|<replicate>")[:16], 16)
domains: closure_world_seed, closure_model_seed
```

| replicate | world_seed | model_seed | origin |
|---|---:|---:|---|
| 0 | `0` | `0` | `registered_local_innate_probe_bundle` |
| 1 | `3088417308357192899` | `1927010475054745962` | `sha256_namespaced_derivation` |
| 2 | `15866878812734162290` | `14088378836987359286` | `sha256_namespaced_derivation` |
| 3 | `2392035072286261000` | `10935975168549115134` | `sha256_namespaced_derivation` |
| 4 | `308563153029491110` | `7189915184686744095` | `sha256_namespaced_derivation` |

Every RNG domain is explicit. `world_seed` reaches `food`, `episode` and `policy`;
`model_seed` reaches `init`. Nothing else reaches either.

Binding: **no** Python `hash()`, **no** ambient RNG, **no** free-form seed CLI flag (the
runner takes a replicate *index* from this registry and there is no way to pass a seed value),
**no** seed search, and **no** seed replacement after a result is seen. The complete matrix and
its hash are committed before the campaign runs.

The four new bundles may change the realized world trajectory and food schedule. They may not
change any scientific parameter, and `assert_no_parameter_drift` refuses if one moved.

## 3. Frozen scientific configuration

Carried over unchanged, read live from its owning module so the record cannot drift from the
code: body and binocular morphology; raycasting; frozen encoder and lineage; predictor and
integrator architecture; energy and hunger dynamics; food geometry and source-generation law;
action candidates; instinct rules and arbitration; every approach / avoid / persist / explore
parameter; the random-walk fallback implementation; collision physics; the bout horizon; eight
bouts per replicate; the feeding contact rule; energy restoration; the continuing-life
contract; observation ordering; and the absence of privileged inputs.

Two prohibitions are structural, not promises:

* **the one-slot food-memory experimental condition is not enabled** and cannot be enabled
  from this campaign — the module never constructs the memory learner;
* **no learned value, predictor score or memory may replace the action chosen by the survival
  ROM** — the ROM's action is the executed action, and a substitution raises.

## 4. Interpretation

**The experimental unit is the replicate, and secondarily the bout — never the transition.**
1536 transitions from one organism are not 1536 observations.

Reported for each replicate: bouts with at least one natural feeding; total natural feedings;
bouts with repeated feeding; `HORIZON` and `STARVED` outcomes; mode counts and proportions;
approach-bout cue-offset change; observer-only true-distance change; energy restoration;
transitions lived after feeding; capped time-to-food; collisions; avoidance proportion; action
replacements; privileged-input violations; and **all five existing local closure criteria
separately**.

### The five closure criteria

Recovered verbatim from the committed local artifact's `functional_closure.checks` — not
restated from memory:

1. `at_least_one_repeated_feeding_in_one_organism`
2. `median_cue_offset_decreases_during_visible_pursuit`
3. `median_post_hoc_food_distance_decreases_during_visible_pursuit`
4. `feeding_restores_energy_and_search_resumes`
5. `zero_privileged_input_or_action_authority_violations`

### Campaign-level support

> **At least three of the five replicates must satisfy all five criteria.**

Fixed here, before execution.

### Hard validity requirements — every replicate, no exceptions

Zero forced feeding · zero privileged-input violations · zero replaced actions · all feeding
contacts physically valid · every feeding restores energy per the frozen contract · no
scientific parameter drift · no unregistered seed · no missing or overwritten attempt · all
artifacts revalidate. The campaign **stops at the first invalid job**.

### Descriptive, not gates

Repeated-feeding rate, starvation rate, collision rate and avoidance proportion are important
descriptive outcomes. They are reported and they are **not** silently promoted into post-hoc
gates.

### Replicate 0 versus the committed local run — predeclared

Replicate 0 must reproduce the committed local run's behavioural outputs **exactly**.

*Why this is portable.* The instinct's decision function receives only the organism's own RNG,
its energy, its raw ray distances and its bounded instinct state. No encoder output, belief or
prediction residual reaches it, and the raycaster and collision core are float64 CPU geometry.
The executed trajectory is therefore independent of the encoder backend; a GPU can move only
the learner state.

**Compared exactly** (integers and strings by equality; energy by float equality, since it is
an exact binary fraction of 1/256): per-bout outcome, `n_transitions`, `mode_counts`, feeding
timesteps, `energy_after` each feeding, `n_collisions`, `n_zero_displacement`,
`capped_time_to_first_food`, `final_energy`, `n_sources_consumed`; and campaign-level
`n_natural_feedings`, `n_episodes_with_a_feeding`, `n_episodes_with_repeated_feeding`.

**Separated as non-behavioural** — reported beside the comparison, never mixed into its
verdict: `mean_residual`, prediction residuals, the integrator and forward-model state hashes,
`wall_seconds`, and `environment`. These depend on the encoder's floating-point backend and on
the wall clock. They are separated **here, before execution**, rather than excused afterwards.

### The permitted conclusion

> The registered survival ROM did or did not produce persistent and coherent food-seeking
> behavior across the five predeclared organisms under the Phase 3-F closure campaign.

Not claimed, in any result derived from this campaign: learned food recognition; general
foraging competence; cognition or understanding; artificial general intelligence; any
population-level statement beyond these five predeclared organisms. Every directed behaviour
the ROM produces is hard-coded instinct, entered in the Emergence Ledger as **not claimable**.

## 5. Orchestration

Scientific logic lives in the repository, never in the notebook:
`seed_world/phase3f_innate_closure.py`, `seed_world/phase3f_replay.py`, and the runner
`tools/run_phase_3f_innate_closure.py` with `verify`, `status`, `campaign`, `run-replicate`,
`validate`, `summarize`, `export-web` and `archive`.

The matrix is derived from the committed registry. The notebook selects no seed and no
replicate. Each replicate runs in its own process. Completed attempts are revalidated and
skipped; incomplete or failed attempts are preserved exactly as they were; a retry uses the
**identical registered seed** in a new append-only `attempt_NNN` directory. The campaign stops
at the first invalid job, never continues from a partial checkpoint, exposes no
parameter-tuning flag, performs no Git write or push, and aggregates only once all five
registered jobs are complete and valid.

**A Colab disconnection is a technical interruption, not a new scientific draw.** Re-running
the notebook continues from the first incomplete registered replicate and does not rerun a
completed valid job.

## 6. Website-replay artifacts

Enough to reconstruct what the organism did on `simbionte.org` later, **without rerunning
Python, loading the encoder, or storing video frames**. Schema `swm-p3f-replay-1.0`.

**Provenance** — scientific version `v0.2`, campaign identity and specification hash, source
Git SHA, settings / morphology / encoder / instinct / schedule hashes, replicate and bout
identities, the registered seed bundle, artifact hashes and the replay-schema version.

**Static world** — world bounds; interior surface polygons; body radius; eye geometry, FOV and
ray configuration; food geometry; and the source schedule with stable source identifiers of
the form `role:layout:eNNNN:sNN`.

**Per-step timeline**, for every bout and step — replicate, bout, step, `tick`
(`simulation_time` is `null`: one transition is one tick and there is no continuous clock);
agent `x`, `y`, heading before and after; energy and hunger before and after; instinct mode
(`avoid` / `approach` / `persist` / `explore`); the persistence state needed to explain the
next decision; requested turn and forward; executed turn, forward and realized translation;
collision indicator; active source identifier; and the feeding, source-consumption,
energy-restoration and terminal events.

**Sensory trace** — the raw ordered per-eye ray distances, in a **separate lazily loadable
file per bout**, so a renderer can animate the organism without downloading it. Finite scalar
distances in world units; never an encoder latent.

**Observer-only separation** — world coordinates, true source positions and true distance are
labelled `observer_only` in every record and listed in the manifest. They are recorded after a
transition has fully resolved and can never enter the agent's decision function, which accepts
only `rng`, `energy`, `ray_profiles` and `state`.

**Refused payloads** — model weights, checkpoints, optimizer states, gradients, encoder
latents, hidden-state tensors, rendered images, machine identifiers, credentials and caches
are refused by an inspecting guard, not by a promise.

**Passivity is proven, not asserted.** A deterministic A/B test runs the same bout with and
without the recorder and requires bit-identical behaviour *and* bit-identical learner state
hashes; a companion test plants a difference and requires the guard to raise.

**Outputs** — one movement file and one optional sensory file per bout, a campaign replay
index, a schema manifest, canonical hashes, and one portable archive with its SHA-256.
`simbionte.org` is **not** built or modified by this campaign.

## 7. What this contract does not do

It authorizes no formal Phase 3-F gate — open decisions **O7** and **O8** remain unresolved.
It creates no new metric, no new threshold beyond the three-of-five rule stated above, and no
new claim. It does not tag v0.2 as closed.
