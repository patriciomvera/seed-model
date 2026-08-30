# Seed World Model — v0.2 (binocular body → energy-bounded innate foraging)

This directory is the complete v0.2 code tree. It is **self-contained** and does not import
from the frozen v0.1 `experiment/seed_world` reference; it reuses v0.1 *idioms* (helper names,
the manifest shape, the `param_sha256` procedure) so artifacts stay legible across versions.
**Frozen v0.1 is untouched** — `experiment/seed_world/instinct.py` still hashes to
`6ab7073a…` and still reproduces v0.1 exactly.

**Current status.** The tree now carries binocular perception, a learned action-conditioned
predictor, online adaptation, autonomous world change, energy and hunger, food-value retention
diagnostics, a bounded food-memory experiment, and an executable **innate-foraging** condition
driven by a v0.2 survival instinct. The local innate-foraging probe is **complete**. The Colab
replication and the final v0.2 closing record are **pending**, and **v0.2 is not yet tagged as
closed**.

**Authoritative design.** [`docs/V0_2_SCOPE.md`](../docs/V0_2_SCOPE.md),
[`docs/V0_2_BINOCULAR_CONTRACT.md`](../docs/V0_2_BINOCULAR_CONTRACT.md) and
[`docs/INSTINCT.md`](../docs/INSTINCT.md). This README **summarizes** those documents; they
remain authoritative. If code and contract disagree, the contract wins.

---

## Developmental overview

| # | Stage | Status | What it established |
|---|---|---|---|
| 1 | **Stage A** — binocular body and geometric validation | **complete** | The inherited morphology validated against its geometry: disc body, two 120°/77-ray eyes, synchronized ordered `(left, right)` percepts. No learning, no inference. |
| 2 | **Stage B** — minimal binocular action-conditioned predictor | **complete** (two frozen runs) | First learned evidence on the fixed two-eye substrate; the early adaptation window and the 1,000-step budget for later phases. |
| 3 | **Online random-walk bridge** — fresh online adaptation | **closed** 2026-08-08 | 10/10 formal runs. The v0.2 binocular package makes the perceptual consequences of ego-motion legible to the predictor **much earlier** under paired fresh online experience. |
| 4 | **Phase 3-D** — autonomous world change | **infrastructure only; not runnable by design** | The instrument exists and is tested; `discovery` refuses because the protocol is a draft and the formal `f_self` checkpoints are absent. |
| 5 | **Phase 3-E** — online accommodation | **closed** 2026-08-15, **exploratory** | Autonomous world change produced large prediction error wherever it reached the latent; 320 single-transition updates per stream **did not** reduce subsequent error against a frozen copy; adaptation degraded static-world prediction in every unit; action sensitivity survived and strengthened; and the frozen perception pipeline **discards three quarters of each eye before encoding**. |
| 6 | **Phase 3-F** — energy, hunger, food value, retention, bounded food memory, innate foraging | **exploratory / diagnostic; innate probe complete, v0.2 closure pending** | Three separate findings, summarized below. |

No stage above is a confirmation. The sealed confirmatory splits were never opened, and open
decisions **O7** and **O8** remain unresolved, so no formal Phase 3-F gate can run.

---

## The v0.2 organizing principle

The tree separates four things that are easy to blur, and keeps them in different modules:

- **Instinct** defines the organism's *survival priority* and its behavioral dispositions.
  It is preinstalled, immutable during a life, and declared in a hashed manifest.
- **Perception** supplies only *locally available* sensory structure — the organism's own
  first-person ray horizon and its own interoceptive state. Never a label, never a map.
- **Learning** models *consequences*. The predictor and integrator learn perceptual dynamics
  from the organism's own prediction error, and may later improve *how* the priority is
  achieved.
- **Memory** stores *acquired* experience. It is not instinct, and in v0.2 it is a separate,
  explicitly bounded experiment rather than part of the organism's default equipment.

The v0.1 random walk survives unchanged in parameters and draw order, but its standing has
changed: in the innate-foraging condition it is the **last-resort exploration rule**, reached
only when no higher-priority disposition applies. It is no longer the primary motor policy.

This is a statement about mechanism and about which module owns which decision. It is **not**
a claim about cognition, understanding, general intelligence, or biological equivalence.

---

## The active instinct module

| | |
|---|---|
| Active v0.2 module | `seed_world/phase3f_instinct.py` |
| Frozen v0.1 module | [`experiment/seed_world/instinct.py`](../experiment/seed_world/instinct.py) — **not renamed, not modified** |
| Version | `0.2` |
| Policy source | `phase3f_instinct.survival_rom_v0_2` |
| `INSTINCT_MANIFEST` hash | `903942e9c7c833d3d5b8404e5b81fb074da3fe3d182f3db4e18ae28d67d394ec` |
| Governing law | [`docs/INSTINCT.md`](../docs/INSTINCT.md), 2026-08-30 append-only amendment |

One primary priority — *survive by maintaining energy; maintaining energy requires seeking
food* — and four dispositions, arbitrated in this fixed order:

| Priority | Disposition | Fires when |
|---|---|---|
| 1 | **avoid** | an extended near surface overlaps the forward sector |
| 2 | **approach** | a compact perceptual discontinuity is visible |
| 3 | **persist** | a pursued signal vanished within the bounded horizon |
| 4 | **explore** | nothing above applies — the inherited v0.1 random walk |

How the decision is made, and what it cannot see:

- Decisions use the **merged, bearing-sorted local ray profiles** of the binocular percept
  already sampled at that step — cut at depth discontinuities into contiguous surface patches.
- **No object label or `kind`, no food identity, no global coordinate, no route, no waypoint,
  no target pose and no god-view input is available.** The decision function accepts four
  keyword-only inputs — the organism's own RNG, its own energy, its own ray profiles and its
  own bounded instinct state — and the absence of a fifth parameter is the mechanism.
- **Bounded and extended surface geometry produce different dispositions.** A compact patch
  bounded on both sides by real depth steps is approached; a patch that runs off the edge of
  the field, or is too wide, is an extended surface and is avoided. The distinction is made
  from ray geometry alone.
- In the innate-foraging condition the **ROM controls the executed action**; the learned value
  selector is not consulted, and a substituted action raises rather than passing unnoticed.
- **Random exploration runs only when the higher-priority rules do not apply**, and it is the
  only rule that consumes the organism's RNG.

Every directed behaviour the ROM produces is **hard-coded instinct**, entered in the Emergence
Ledger as **not claimable**. Preinstalling a capacity forfeits the right to call it emergent,
and the forfeited list is carried in the manifest and in the amendment.

---

## The Phase 3-F organism

Responsibility → module. Detail lives in the authoritative documents linked below, not here.

| Responsibility | Module |
|---|---|
| Energy as a bodily resource, hunger as its deficit, weakness as its consequence | `seed_world/phase3f_energy_body.py` |
| Interoceptive hunger and the one food-linked teaching signal | `seed_world/phase3f_hunger.py` |
| Food/source lifecycle: deterministic placement, the pre-declared within-bout succession | `seed_world/phase3f_energy_food.py` |
| The bout: world, body, contact, terminal verdicts | `seed_world/phase3f_energy_episodes.py` |
| The agent and its enforced causal order | `seed_world/phase3f_energy_agent.py` |
| Successful-trajectory credit — the value learner's backward pass | `seed_world/phase3f_energy_credit.py` |
| Passive, append-only checkpoints and lineage identity | `seed_world/phase3f_energy_checkpoints.py` |
| Retention instrumentation (strictly passive observer) | `seed_world/phase3f_energy_retention.py` |
| Retention analysis and the control comparison | `seed_world/phase3f_energy_analysis.py` |
| One-slot episodic food memory and the atomic episode-level update | `seed_world/phase3f_energy_memory.py` |
| The innate behavioral loop — motor authority and continuing life | `seed_world/phase3f_innate.py` |
| The v0.2 survival instinct | `seed_world/phase3f_instinct.py` |
| The Emergence Ledger (Gate C) | `seed_world/phase3f_ledger.py` |
| Orchestration, run shapes and the shut formal gate | `seed_world/phase3f_energy_run.py` |
| Runner / CLI | `tools/run_phase_3f_energy.py` |

Authoritative records:
[protocol](../docs/V0_2_PHASE_3F_ENERGY_FORAGING_PROTOCOL.md) ·
[amendment](../docs/V0_2_PHASE_3F_ENERGY_FORAGING_AMENDMENT.md) ·
[local probe](../docs/V0_2_PHASE_3F_ENERGY_FORAGING_LOCAL_PROBE.md) ·
[retention result](../docs/V0_2_PHASE_3F_ENERGY_FORAGING_RETENTION_RESULT.md) ·
[food-memory result](../docs/V0_2_PHASE_3F_ENERGY_FORAGING_FOOD_MEMORY_RESULT.md) ·
[innate-foraging result](../docs/V0_2_PHASE_3F_INNATE_FORAGING_RESULT.md).

### The food contract used by the innate probe

The innate-foraging condition uses a **continuing-life** contract:

- feeding occurs **naturally**, through physical contact resolved by the environment;
- the consumed source **restores energy** through the registered energy mechanism;
- feeding **does not terminate the bout**;
- **another pre-declared source may become active** — drawn before the bout from the same
  deterministic food stream, and never disclosed to the organism;
- the organism continues until **`HORIZON`** (alive when the registered horizon runs out) or
  **`STARVED`**;
- **repeated feeding can therefore occur within a single bout.**

This does **not** replace the historical **`FED` / `STARVED`** terminal contract, under which
a contact ends the bout. That contract is unchanged and still governs the earlier Phase 3-F
diagnostics — the local probe, the retention probe and the food-memory probe. The
continuing-life contract belongs to the innate condition alone and is governed by
[`docs/V0_2_PHASE_3F_INNATE_FORAGING_RESULT.md`](../docs/V0_2_PHASE_3F_INNATE_FORAGING_RESULT.md)
and the 2026-08-30 amendment in [`docs/INSTINCT.md`](../docs/INSTINCT.md).

### The three Phase 3-F findings

All three are `EXPLORATORY_DIAGNOSTIC_ONLY` with `verdict: null`. None resolves **O7** or
**O8**, and none authorizes a formal campaign.

**1. Retention diagnostic** — [full record](../docs/V0_2_PHASE_3F_ENERGY_FORAGING_RETENTION_RESULT.md)

Natural food value **could** be written: ten naturally `FED` trajectories produced writes.
Later `STARVED` learning **usually erased it** — 145 of 197 post-`STARVED` observations
decreased a stored trace, against 0 of 45 post-`FED`, with a median 8.8% of the immediate
write surviving to the end of learned training. **Action coupling remained unresolved**: the
lived food-reaching action sat at chance rank (8.209 against 8.0), but the value had largely
vanished, so "uncoupled" and "gone before it could couple" could not be separated.

**2. One-slot food-memory experiment** — [full record](../docs/V0_2_PHASE_3F_ENERGY_FORAGING_FOOD_MEMORY_RESULT.md)

Stored food traces **survived** later `STARVED` episodes: 0 of 223 post-`STARVED` observations
decreased a trace, against the control's 145 of 197, and all 10 material writes ended learned
training above where they were written. **Behavioral action rank remained at chance** — 8.409
against a chance level of 8.0, marginally worse than the control's 8.209. The mechanism
**improved retention and did not create food-seeking behavior**, which makes the negative a
cleaner one: the value demonstrably persists and the actions are still at chance.

**3. Innate-foraging probe** — [full record](../docs/V0_2_PHASE_3F_INNATE_FORAGING_RESULT.md)

One integrated exploratory run, real frozen encoder, one registered seed, 8 bouts × 192
transitions, 529.5 s. No seed search, no tuning, no retry, no memory mechanism.

| | |
|---|---|
| Natural feedings | **7**, across **5 / 8** bouts |
| Repeated feeding within one organism | **2** bouts |
| Actions by disposition | **849** approach · **371** avoid · **261** explore · **55** persist |
| Energy after every feeding | restored to **1.0**, 7 / 7 |
| Cue offset during visible pursuit | 0.381 → **0.092** rad (decreasing) |
| Post-hoc true distance to source | 9.61 → **7.50** (decreasing; sidecar only) |
| Privileged-input violations | **0** |
| Replaced actions | **0** |
| Outcomes | **5 `HORIZON` / 3 `STARVED`** |
| Local exploratory closure criteria | **all five passed** |

**Honest limitation.** The rule is geometry-only and **cannot identify food as an object
kind** — it approaches any compact discontinuity, food or rock, by design. Avoidance still
consumed **24.2%** of transitions, and **three bouts starved** with no meal at all. The result
establishes **coherent innate foraging in one local exploratory run**, not general food-seeking
competence.

---

## Running

```bash
cd v0_2
pytest                          # the full v0.2 suite; '-m "not slow"' skips real-weights tests
python -m seed_world.manifest   # regenerate manifests/morphology_manifest.json
python tools/gen_golden_fixture.py     # regenerate the v0.1-config golden fixture
python tools/generate_discovery.py     # regenerate the Small discovery dataset (~30 min CPU)
```

The `slow` tests verify the real frozen DINOv2-small weights against the committed
`param_sha256` and reproduce the golden latent; they skip automatically when
torch/transformers or the weights are unavailable.

### Phase 3-F — the current route

```bash
cd v0_2
python tools/run_phase_3f_energy.py innate-foraging-probe --encoder real
```

That is the **current** Phase 3-F command: the v0.2 survival ROM with motor authority and the
continuing-life food contract. It is exploratory, carries `verdict: null`, needs no token, and
writes under its own protocol identity `swm-p3f-0.4-innate-foraging-probe-v1`.

### Phase 3-F — historical diagnostics and support commands

These still exist and still run. They are **superseded diagnostics under the historical
`FED`/`STARVED` terminal contract**, not the current organism, and must not be read as the
current route.

```bash
cd v0_2
python tools/run_phase_3f_energy.py verify              # identity, gates, firewalls, decisions
python tools/run_phase_3f_energy.py manifests           # write every durable declaration
python tools/run_phase_3f_energy.py workload            # registered counts (read-only)
python tools/run_phase_3f_energy.py status              # revalidate durable artifacts
python tools/run_phase_3f_energy.py smoke               # ENGINEERING plumbing, forced fixtures
python tools/run_phase_3f_energy.py local-probe         # HISTORICAL non-scientific natural probe
python tools/run_phase_3f_energy.py retention-probe     # HISTORICAL passive retention diagnostic
python tools/run_phase_3f_energy.py food-memory-probe   # HISTORICAL bounded-memory condition
```

`formal-job` and `campaign` exist only so that attempting them **fails loudly and explains
itself**: open decisions **O7** and **O8** are unresolved, and there is deliberately no
`--token` flag. No scientific parameter is exposed as a flag anywhere on this CLI — the only
options are `--encoder` and `--out-dir`.

The earlier hunger-driven path (`tools/run_phase_3f.py`, with `step-zero`, `exposure-guard`,
`smoke`, `verify`, `workload`, `status`) is retained for provenance and is superseded by the
energy-bounded path above.

---

## Current next step

The Phase 3-F **closure campaign** is prepared and **not yet executed**.

| | |
|---|---|
| Notebook | [`notebooks/swm_phase3f_innate_foraging_v0_2_colab.ipynb`](../notebooks/swm_phase3f_innate_foraging_v0_2_colab.ipynb) |
| Contract | [`docs/V0_2_PHASE_3F_INNATE_FORAGING_COLAB_CLOSURE.md`](../docs/V0_2_PHASE_3F_INNATE_FORAGING_COLAB_CLOSURE.md) |
| Campaign identity | `swm-p3f-0.4-innate-foraging-colab-closure-v1` |
| Specification hash | `4473409d444d2d8776fdb0632f3760291456c73d142e3aa24ab1fbef4113fc41` |
| Pinned implementation SHA | `11e52559703f82a46c7f9bde8d6878cead570b49` |
| Runner | `tools/run_phase_3f_innate_closure.py` |

Five predeclared replicates, eight bouts each, forty bouts, one process per replicate, the
real frozen encoder, the existing organism and the existing continuing-life food contract.
Replicate 0 reuses the registered local bundle and reproduces the committed local run;
replicates 1–4 are derived from a namespaced SHA-256 and committed before execution. The
notebook defaults to verify-only and refuses to run without an explicit authorization switch.

The remaining v0.2 work, in order:

1. ~~create the Colab notebook for the Phase 3-F replication~~ — **done**, pinned to
   `11e5255`, the commit that carries the campaign runner and replay exporter;
2. run the pre-declared closure campaign **without tuning**;
3. write the final v0.2 closing record;
4. create the final version tag.

**v0.2 remains open.** It is not tagged, and it stays open until the campaign has run and the
closing record is written.

**Roadmap, not completed functionality.** v0.3 is expected to build on this substrate by
combining stable instinctive priorities with **acquired memory** and **additional perceptors** —
so that instinct continues to define what must be accomplished while learning and memory
improve how it is accomplished. Nothing in that sentence is implemented, and the v0.3
deferrals recorded in [`docs/INSTINCT.md`](../docs/INSTINCT.md) — food-specific associative
memory, learned cue associations, episodic replay, route learning, behaviour-modifying active
memory, learning from peers, and reproduction — all remain deferred.

---

# Historical record

The sections below preserve the earlier v0.2 stages. They are compressed but not rewritten;
each links to its authoritative document.

## Stage A — binocular body and geometric validation

Pure engineering: validate the inherited binocular morphology (contract §2/§5/§6) against its
geometry. Stage A itself introduced no learning, predictor, encoder inference, moving objects
or training — later stages in this same tree do. The tests in `tests/` (grouped by contract
§12) **are** the Stage A gate.

| Module | Responsibility |
|---|---|
| `provenance.py` | `canonical_json` / `sha256_of` — the one shared hashing helper |
| `geometry.py` | `Polygon`, `World`, ray/segment + point/segment math (shared surfaces) |
| `morphology.py` | **The one authoritative `MorphologyConfig`** — single derivation path |
| `pose.py` | `BodyPose`: body-fixed eye geometry → world coordinates |
| `collision.py` | Full-body disc spawn validation, swept-disc translation, sliding |
| `raycasting.py` | Per-eye cast from arbitrary origin/axis; bin-center; own body excluded |
| `binocular.py` | Synchronized, ordered `(left, right)` percepts |
| `encoder_guard.py` | Load frozen DINOv2-small weights, verify `param_sha256` (check only) |
| `manifest.py` | Morphology manifest (`{content, manifest_sha256, provenance}`) + replay header |
| `render_debug.py` | Researcher-only top-down view (never an agent input) |

`MorphologyConfig` is the single source of truth: no other module re-derives morphology.

**Finishing-detail decisions settled at implementation (contract §14).** §14.3 disc collision
is the config-space equivalent: the disc center is swept as a point against each surface's
radius-`R` capsule (`R = r + CONTACT_EPS`), and sliding removes only the into-surface normal
component, so the disc slides along walls and around convex corners and never penetrates.
`CONTACT_EPS` (1e-6) stays distinct from the radius. §14.4 fixes manifest
`morphology_manifest.json`, schema `morphology-manifest-1.0`, canonical serialization =
sorted-key compact JSON with floats rounded to 9 decimals, hash = SHA-256 over `content`.
Ray count (§7) is fixed at 77/eye — v0.1 angular parity, 120°/77 = 1.5584°/ray, ~0.26% from
v0.1's 1.5625°/ray — exposed as the `n_rays_per_eye` config parameter.

## Perception → latent pipeline (Stage A → B bridge)

Turns world state into encoded binocular transitions. Every stage is inherited from v0.1
exactly (the encoder `param_sha256` certifies only the weights, so rasterization and
preprocessing are pinned and golden-tested too):

| Module | Role |
|---|---|
| `render.py` | Bit-exact v0.1 `HorizonRenderer` (distances → strip), pure NumPy |
| `encoder.py` | v0.1 DINOv2-small per eye, shared weights; hash guard at load, no inference before it |
| `pipeline.py` | `BinocularLatent(z_L, z_R)` — no fusion/disparity/depth; perception-pipeline manifest + live processor-drift check |
| `policy.py` | v0.1 `random_walk_action`, imports no world/perception |
| `layouts.py` | Layout gen + discovery/held-out split at generation time; hashed manifest; disc-valid spawns |
| `dataset.py` | Paired-arm rollout; payload (`.npz`) structurally separate from provenance (`.json`) |

**Golden fixture** (`tools/gen_golden_fixture.py`): a v0.1-config strip is reproduced
bit-identically everywhere; the latent bit-identically only within the recorded env.

## Discovery dataset

Two strictly-paired morphology arms from one authoritative config — **primary binocular**
(`b=0.5D`, α=±30°, 180° union panorama) and the **duplicated-channel capacity control**
(`b=0`, `s=0`, `f=r=0.5D`, `α=0`, 120° union panorama → bit-identical channels, `z_L==z_R`).
The identical channels come from **two coincident casts**, not a copied one. The trajectory is
built once per (layout, trajectory), morphology-free, then encoded through both arms, so
pairing holds by construction. Model-facing payload is
`(transition_id, z_L_t, z_R_t, action, z_L_t1, z_R_t1)`; god's-eye provenance is a separate
sidecar. Held-out layouts are reserved and never touched.

**What this pair does and does not license** (contract §17, SCOPE 2026-07-25 amendment). The
comparison bundles **five** differences — interocular separation/parallax, eye-axis
orientation, union panorama (180° vs 120°), inter-channel diversity, and eye-origin
longitudinal position (the duplicated origins sit ≈`0.0669873D` farther forward, at `f=r=0.5D`
rather than `f_primary=(√3/4)D≈0.4330127D`). Channel **capacity is not** among them: channel
count, ordering, per-channel dimensionality (384-d) and total model-facing input
dimensionality are held constant. So this is a valid *capacity-matched* control — any
primary-over-duplicated advantage is evidence for the full binocular morphology package versus
capacity-matched duplicated input, **not** evidence for a causal effect of interocular
separation alone. The **co-located divergent control**, which *would* isolate lateral
separation, is **reserved and was not generated**.

*Preserved legacy identifier:* the arm name, `eye_placement` value and file names use
`colocated`. That string is hashed into the morphology manifest and into every
`transition_id`, so it is not renamed; it denotes the duplicated-channel capacity control.

`datasets/discovery_small_v1/` — the first-look set: 8 discovery / 4 held-out layouts,
4 trajectories × 100 steps, **3200 transitions/arm**, latents float32. Generated on this CPU
stack (torch 2.12.0+cpu, transformers 5.9.0); determinism is within-stack only.

## Stage B — minimal binocular predictor (first look)

The smallest learned action-conditioned predictor that consumes the two ordered eye latents.
Authoritative design: [`docs/V0_2_STAGE_B_CONTRACT.md`](../docs/V0_2_STAGE_B_CONTRACT.md). It
changes no body, perception, encoder, policy, layout or emitted datum — Stage A is read-only
input.

| Module | Role |
|---|---|
| `stage_b_config.py` | The one frozen config; every value ported from **executable** v0.1 with its source symbol |
| `stage_b_model.py` | `BinocularResidualActionForwardModel` (latent width 384→768) + loss/metric library |
| `stage_b_data.py` | Hash verification, deterministic 6/2 discovery split, cross-arm pairing, held-out rejection |
| `stage_b_run.py` | Freeze (manifests) and run (train, evaluate, emit) — deliberately separate |
| `stage_b_report.py` | Renders `STAGE_B_FIRST_LOOK.md` from the metrics artifact |

**Only authorized adaptation:** latent width `384 → 768` over the ordered `[z_L; z_R]`
concatenation, input order `[z_L; z_R; a]`. The **first learned affine layer is the entire
fusion mechanism** — no disparity, interocular distance, pose or left-minus-right channel.

**Inherited from executable v0.1, not from narrative:** training loss is the *complete*
composite `cos + 0.10·MSE` (per eye, equal weight); checkpoint selection and the plateau rule
use **cosine only**; `PSS = 1 − E_model/E_copy`; `ADI = 1 − E_model/E_shuffle`. See contract §14.

Two conditions × three paired seeds `[0,1,2]`, 6 train / 2 validation discovery layouts,
**0 held-out**. The four held-out layouts stay sealed.

```bash
cd v0_2
python tools/run_stage_b.py freeze --source-commit <implementation commit>
python tools/run_stage_b.py run    --freeze-commit <freeze commit>
```

Stage B outputs land in `experiments/stage_b_first_look_v1/` — never inside
`datasets/discovery_small_v1/`.

| Experiment | Status | What it established |
|---|---|---|
| [`stage_b_first_look_v1`](experiments/stage_b_first_look_v1/STAGE_B_FIRST_LOOK.md) | complete | First predictor evidence on the fixed two-eye substrate. Validated every 1,000 steps, so step 1,000 was the first eligible checkpoint and was selected in 6/6 runs — the minimum was **left-censored**. |
| [`stage_b_first_look_v2`](experiments/stage_b_first_look_v2/STAGE_B_FIRST_LOOK_V2.md) | complete | Same protocol, **finer validation cadence only**. Selected checkpoints fall at **steps 500–700**, bracketed on both sides, resolving the v1 left-censoring. v1/v2 shared-step parity was exact (max abs Δ `0.0`), so the denser grid changed observation, not training. |

Both experiments are frozen and reproducible; neither is rewritten in place. The project-level
consequences are recorded in
[`docs/V0_2_ADAPTATION_EFFICIENCY_NOTE.md`](../docs/V0_2_ADAPTATION_EFFICIENCY_NOTE.md) and
summarized in the 2026-07-27 project note in [`docs/V0_2_SCOPE.md`](../docs/V0_2_SCOPE.md).

## Online random-walk bridge (`online_random_walk_bridge_v1`) — **closed**

A prospective comparison of a **v0.1-derived arm** (point body, 100°/64-ray monocular sensor,
384-d latent) and the **current v0.2 primary binocular arm** (disc `r = 0.5D`, two 120°/77-ray
eyes, 768-d ordered latent) under a common **online-generated random-walk** regime in a
**static** world.

Authoritative design:
[`docs/V0_2_ONLINE_RANDOM_WALK_PROTOCOL.md`](../docs/V0_2_ONLINE_RANDOM_WALK_PROTOCOL.md) —
**frozen 2026-08-01**, protocol version `swm-orw-1.0`.

| Module | Role |
|---|---|
| `online_config.py` | the one registered configuration; asserts the registered arithmetic at import |
| `online_seeds.py` | stable namespaced SHA-256 seed derivation (Python `hash()` prohibited) |
| `online_layouts.py` | the 48-layout bank — 32 train / 8 validation / 8 **sealed** confirmatory |
| `online_streams.py` | persistent trajectory streams, paired exogenous commands, jointly valid starts |
| `online_arms.py` | the two arm adapters — body, movement, perception, predictor, loss, metrics |
| `online_exposure.py` | exposure accounting and its registered invariants (**no stopping rule**) |
| `online_records.py` | evaluation, selection, the durable selection record, god's-eye sidecars |
| `online_figures.py` | the three required figure families, deterministic |
| `online_run.py` | run config, the formal-execution guard, freeze, and one (arm, replicate) run |

**Registered design.** 256 persistent training streams, batch 256, one fresh sequential
transition per stream per optimizer update, **no replay, no resets**, exactly **1,000
updates** — 256,000 generated = distinct = presented transitions, each presented once (91.43%
of historical v0.1's 280,000; an 8.57% shortfall, similar in magnitude, **not identical**).
Validation is a frozen bank of 3,200 transitions per arm. Five paired replicates.

**Matched movement** means matched *exogenous attempted commands*, not matched realized
trajectories. **No common cross-version competence coordinate is authorized** — claims such as
"v0.2 learned faster than v0.1" are prohibited by the protocol (§10.5).

```bash
cd v0_2
python tools/run_online_bridge.py verify     # protocol vs its frozen integrity record
python tools/run_online_bridge.py dry-run    # manifests only, no training
python tools/run_online_bridge.py smoke      # the NON-SCIENTIFIC engineering smoke test
python tools/run_online_bridge.py capacity   # 256-stream feasibility check
```

The formal campaign completed on 2026-08-08 — 10/10 runs, five paired replicates, one valid
attempt per job, no replay. The closing record is
[`docs/V0_2_ONLINE_BRIDGE_CLOSING.md`](../docs/V0_2_ONLINE_BRIDGE_CLOSING.md). The one
permitted reading is that the v0.2 binocular package makes the perceptual consequences of
ego-motion legible to the predictor **much earlier** under paired fresh online experience — a
statement about adaptive efficiency within the observed budget, **not** about eventual quality,
and never attributable to binocular vision alone.

**Colab runner:**
[`notebooks/swm_online_random_walk_bridge_v1_colab.ipynb`](../notebooks/swm_online_random_walk_bridge_v1_colab.ipynb).
The monocular arm remains a reserved future morphology control, not the current route.

## Phase 3-D — dynamic-world discovery (`phase_3d_discovery_v1`)

The first phase in which **objects move on their own**. A frozen `f_self`, trained only in the
static binocular world, is evaluated on matched static/moving counterfactuals to ask what
structure appears in its residual when part of the world changes autonomously.

Authoritative design:
[`docs/V0_2_PHASE_3D_DISCOVERY_PROTOCOL_DRAFT.md`](../docs/V0_2_PHASE_3D_DISCOVERY_PROTOCOL_DRAFT.md)
— a **DRAFT, not frozen, not a preregistration**, which cannot authorize a run. Build details:
[`docs/V0_2_PHASE_3D_IMPLEMENTATION_PLAN.md`](../docs/V0_2_PHASE_3D_IMPLEMENTATION_PLAN.md).

| Module | Role |
|---|---|
| `phase3d_config.py` | the one configuration; structural constants and the **eleven candidate decisions**, none approved |
| `phase3d_seeds.py` | namespaced SHA-256 derivation for the four RNG domains |
| `phase3d_layouts.py` | the four-way split bank — calibration / discovery / validation / **sealed** confirmatory |
| `phase3d_dynamics.py` | the autonomous-dynamics interface, one candidate law, and the `WORLD_DYNAMICS_MANIFEST` |
| `phase3d_world.py` | branch worlds: a collision world **without** the object, a perception world **with** it |
| `phase3d_resets.py` | the manifest-driven periodic reset policy and its accounting |
| `phase3d_rollout.py` | paired static/moving trajectories, pair and transition identity, the god's-eye sidecar |
| `phase3d_checkpoints.py` | manifest-ordered `f_self` loading, hash and provenance verification |
| `phase3d_factorial.py` | the four raw cells, the deterministic action shuffle, the three contrasts |
| `phase3d_coverage.py` | the calibration-only spatial-coverage audit and reset-interval recommendation |
| `phase3d_artifacts.py` | campaign index, export packaging, reconstruction, one-command validation |
| `phase3d_run.py` | orchestration, the engineering smoke, and the discovery guard |

**The instrument** (SCOPE 2026-07-20). All four raw cells are persisted **before** any derived
quantity — `E_SC`, `E_SS`, `E_MC`, `E_MS` — and then `Δ_self = E_SS − E_SC`,
`Δ_world = E_MC − E_SC` and `I = (E_MS − E_MC) − (E_SS − E_SC)` are reported **separately and
never collapsed into one score**. `E` is the authoritative Stage B metric and is not redefined.

**The pairing.** The agent's trajectory is **bit-identical** across the static and moving
branches, because the agent collides against a world the autonomous object is not in. In both
branches the object is opaque, casts into range measurements and can occlude — it simply cannot
push, block or deflect the agent. **Exposure is counted in evaluated transitions**, not
optimizer updates.

```bash
cd v0_2
python tools/run_phase_3d.py verify                    # config integrity + discovery blockers
python tools/run_phase_3d.py coverage-audit            # calibration-only; no encoder, no predictor
python tools/run_phase_3d.py smoke                     # the NON-SCIENTIFIC smoke (calibration only)
python tools/run_phase_3d.py validate --campaign-dir <dir>
python tools/run_phase_3d.py discovery                 # REFUSES, and says exactly why
```

**Not runnable, by design.** `discovery` refuses because the protocol is a draft, all eleven
scientific decisions await approval, and the formally selected `f_self` checkpoint artifacts
are **not present in this repository**. Green infrastructure is not a reason to run a campaign.

## Phase 3-E — online accommodation (`phase_3e_online_accommodation_v1`) — **closed**

Closing record: [`docs/V0_2_PHASE_3E_CLOSING.md`](../docs/V0_2_PHASE_3E_CLOSING.md) —
2026-08-15, protocol `swm-p3e-0.1-exploratory`, arm `v02_binocular`, **exploratory throughout**.
Protocol and full results narrative:
[`docs/V0_2_PHASE_3E_ONLINE_ACCOMMODATION.md`](../docs/V0_2_PHASE_3E_ONLINE_ACCOMMODATION.md).

Modules: `phase3e_config.py`, `phase3e_sensory.py`, `phase3e_world.py`, `phase3e_online.py`,
`phase3e_report.py`, `phase3e_run.py`. Runner: `tools/run_phase_3e.py`.

The object configuration was **derived, not chosen**: radius `1.702477`, speed `0.600`, ladder
rung 15 of 24, guard `PASS_AT_RECORDED_BOUND`. Perceptual targets were met except the latent
one — the encoded-latent change rate reached 67.7% against a 75% target, and the cause is
structural: the frozen perception pipeline discards three quarters of each eye before encoding.

**What may be said**, with this body, this frozen encoder, this exposure and one fixed online
learning rate of `1e-4`: autonomous world change produced large prediction error wherever it
reached the latent; 320 single-transition updates per stream did not reduce subsequent error
relative to a frozen copy; adaptation degraded static-world prediction in every unit; action
sensitivity survived and strengthened. **What may not be said**: that the agent *cannot*
accommodate — only that it did not, here, at this rate, with 9.7% delivery; that online
learning is harmful in general — one rate was tested by design; or that the encoder aperture is
the *only* cause — it is the first broken link, not a proven sole cause. The run was executed
twice from the same seeds and the pre-update residual series matched **bit for bit across all
80 units**.
