# Replay Log Contract — REPLAY_SCHEMA v0.1

**Milestone:** Seed World Model **v0.1** — *ego-motion subtraction*.

The Python→JS contract for the **web replay file**: the single JSON document the
Python experiment writes and the static web visualization reads. It is a sibling
of `SCHEMA.md` (the in-memory `Percept` contract); this document governs the
*serialized replay* the browser consumes.

Like `SCHEMA.md`, this is **living and versioned**. The percept and the replay
will grow (embeddings, predictions); every change is a dated entry in the
[Changelog](#changelog). Read the version before trusting any field.

Source of truth for v0.1: `experiment/seed_world/world.py` (`World`, `Agent`,
`Sensor`) and `experiment/seed_world/perception.py` (`HorizonRenderer`). Field
names and render params below are copied from that code, not paraphrased. The
writer is `experiment/seed_world/replay_log.py`.

---

## 1. Shape: one JSON object = header + steps

The world is **static** (only the agent moves), so everything scene-level is
written **once** in a header; only the changing pose and percept are per-step.

```json
{
  "header": { ... written once ... },
  "steps":  [ { ... per step ... }, ... ]
}
```

Nothing redundant is logged. The god-view rays AND the horizon strip are both
**derived on the JS side** from `pose + distances + sensor + render` — they are
not stored.

---

## 2. Header (written once)

| Field | Type | Meaning |
|---|---|---|
| `schema_version` | string | `"0.1"` — this contract's version. |
| `world` | object | Bounds + object polygons for the top-down (god) view. |
| `sensor` | object | Ray-casting params; fixes each ray's angle and the value scale. |
| `render` | object | Everything JS needs to reproduce the horizon strip **identically**. |
| `ray_ordering` | object | The right→left convention + mirror warning, machine-readable. |
| `trajectory_source` | string | How the poses were produced, e.g. `"random_walk"`. |
| `instinct_version` | string \| null | Version of the preinstalled instinct (`seed_world/instinct.py`) that drove the run. Run provenance (§2.6). |
| `instinct_manifest_hash` | string \| null | SHA-256 of the `INSTINCT_MANIFEST`, tying the run to the exact instinct declaration used (§2.6). |
| `policy_source` | string \| null | Which preinstalled policy produced the motion, e.g. `"instinct.random_walk_with_surface_clearance"` (§2.6). |

### 2.1 `world`

```json
"world": {
  "width": 20.0,
  "height": 20.0,
  "objects": [
    { "kind": "square",   "vertices": [[12.5,8.5],[15.5,8.5],[15.5,11.5],[12.5,11.5]] },
    { "kind": "triangle", "vertices": [[8.0,16.5],[6.84,13.75],[9.16,13.75]] }
  ]
}
```

- The plane is `[0, width] x [0, height]`; its rectangular boundary is a
  perceptible wall (draw it as the outer frame).
- Each object is a closed polygon given as an ordered vertex ring (last connects
  to first). `kind` is a **god-view label only** — a convenience for coloring the
  top-down view. The agent never perceives it (distance-only percept; see
  `SCHEMA.md` §4). Do **not** surface `kind` as if the agent knew it.

### 2.2 `sensor`

```json
"sensor": { "fov_deg": 100.0, "n_rays": 64, "max_range": 1000.0, "no_hit_value": 1000.0 }
```

Same fields as the `Sensor` dataclass. With `n_rays` and `fov_deg` these fix the
angle of every ray (see §4). `no_hit_value` is the distance written when a ray
hits nothing within `max_range` (defaults to `max_range`).

### 2.3 `render` — MISMATCH HERE = DIVERGENT STRIP

```json
"render": {
  "mapping": "log", "render_range": 28.284,
  "knee_frac": 0.1, "min_thickness": 0.06, "min_opacity": 0.05,
  "edge_softness": 0.15, "height": 64, "width": 224
}
```

> **These are the exact `HorizonRenderer` parameters the Python experiment used.
> If the JS strip renderer does not use the SAME values and the SAME formulas
> below, the web horizon will silently diverge from what the experiment
> encodes.** The strip is not free decoration — later it is the encoder's input.
> Read these from the file; never hard-code them in JS.

To reproduce a column's pixels from a ray distance `d` (world units), JS must
replicate Python exactly:

```
R = render_range,  k = max(knee_frac * R, eps)
d = clamp(d, 0, R)
# nearness (near=1, far=0), by `mapping`:
  linear:  n = 1 - d/R
  log:     n = 1 - ln(1 + d/k) / ln(1 + R/k)      # v0.1 default
  inverse: n = k / (k + d)
# per-column band, over rows y in [-1, 1] (y_i = (i + 0.5)/height * 2 - 1):
  half      = min_thickness + (1 - min_thickness) * n
  intensity = min_opacity   + (1 - min_opacity)   * n
  edge      = edge_softness * (1 - n) + 2/height
  pixel(y)  = intensity * 0.5 * (1 - tanh((|y| - half) / edge))
```

Columns are laid left→right after applying the ray-ordering reversal in §4
(agent-left on the left of the image).

### 2.4 `ray_ordering` — READ BEFORE RENDERING

```json
"ray_ordering": {
  "convention": "right_cw_to_left_ccw",
  "index_0": "agent_rightmost_ray",
  "index_last": "agent_leftmost_ray",
  "offset_formula_rad": "-fov/2 + (i + 0.5) * fov / n_rays",
  "warning": "First-person strip: map distances[0] to the RIGHT (or reverse before drawing). Naive left-to-right rendering MIRRORS the horizon."
}
```

> `distances[0]` is the agent's **rightmost** ray; `distances[n_rays-1]` the
> **leftmost**. A first-person strip must put `distances[0]` on the **right**.
> Plot the array left-to-right naively and the horizon renders **mirrored** — a
> silent, plausible-looking left/right flip (see `SCHEMA.md` §1.1).

### 2.5 `trajectory_source`

A string recording, **in the data**, how the poses were generated. This is a
**perceptual-loop demo, NOT learned behavior**: v0.1 has no predictor and no
policy. Recording the source keeps that honest; a future version with a trained
agent would set a different value here.

Known values:

- `"random_walk"` — random turn + forward move, boundary-clamp only. The agent
  could **ghost through interior objects** (a movement bug). Retired.
- `"random_walk_with_slide"` — **current.** Random turn + collision-aware forward
  move: the agent slides against walls **and** object edges (tangent projection)
  and never ends a step inside a polygon. Same contract shape (pose + distances);
  only *how the poses were produced* changed.

### 2.6 Instinct provenance — `instinct_version`, `instinct_manifest_hash`, `policy_source`

Three header fields that record, **in the data**, the exact **preinstalled
instinct** (`experiment/seed_world/instinct.py`) that produced the motion. They
**extend the `trajectory_source` discipline** (§2.5): where `trajectory_source`
says *how the poses were mechanically produced* (e.g. collision-aware walk),
these say *which hard-coded, non-learned behavior drove it*. v0.1 has no
predictor and no learned policy — the motion is instinct — and recording it keeps
that honest and forensically traceable.

```json
"instinct_version": "0.1",
"instinct_manifest_hash": "b73d6f…e75e",
"policy_source": "instinct.random_walk_with_surface_clearance"
```

| Field | Source | Meaning |
|---|---|---|
| `instinct_version` | `instinct.INSTINCT_VERSION` | Version of the instinct layer; bumps when preinstalled behavior changes. |
| `instinct_manifest_hash` | `instinct.manifest_hash()` | SHA-256 over the canonical `INSTINCT_MANIFEST` serialization. Any change to a rule (a parameter, a name, a declared information source, the version) changes this digest, so a run is tied to the *exact* instinct it used. |
| `policy_source` | `instinct.POLICY_SOURCE` | Human-readable name of the composed policy that produced the poses. |

- These are **run-provenance metadata only**. The **per-step contract is
  unchanged** — steps are still `pose{x,y,heading}` + `distances[n_rays]`.
- They are **not needed to render** the god-view or the horizon strip; the
  frontend may surface them (e.g. a provenance caption) but reads them
  **dynamically from the header** — no field is hard-coded, so a value change
  needs no JS change.
- **Nullable.** A writer that records no instinct provenance leaves them `null`
  (honestly "unknown"), rather than a fabricated value.

---

## 3. Steps (one per time step)

```json
{ "step": 0, "pose": { "x": 6.0, "y": 8.0, "heading": 0.349 },
  "distances": [12.34, 12.01, 11.88, "... n_rays raw world-unit floats, right→left ..."] }
```

| Field | Type | Meaning |
|---|---|---|
| `step` | int | 0-based index. |
| `pose.x`, `pose.y` | float | Agent position, world units. |
| `pose.heading` | float | Heading in **radians** (0 = +x, CCW positive). |
| `distances` | float[`n_rays`] | Raw world-unit ray distances, ordered per §4. Rounded to ~3 decimals to keep the file small. |

`distances` length equals `sensor.n_rays` on **every** step. From `pose` +
`distances` + `sensor`, JS derives the god-view rays (each ray leaves `pose` at
angle `heading + offset_i` and ends at distance `distances[i]`) and the horizon
strip (§2.3). Nothing else is needed or stored.

---

## 4. Deriving ray angles (god view)

Rays are **bin-center** sampled. Ray `i` (0-based) points at absolute world angle:

```
angle_i = heading + (-fov/2 + (i + 0.5) * fov / n_rays)      # radians, fov in radians
```

`i = 0` is the most clockwise (agent's right); `i = n_rays-1` the most
counter-clockwise (agent's left). The god-view segment for ray `i` runs from
`(pose.x, pose.y)` to `(pose.x + cos(angle_i)*distances[i], pose.y + sin(angle_i)*distances[i])`.

---

## 5. Not in v0.1 (deferred)

- **No embeddings.** The latent panel waits until the predictor exists. Logging
  stub embeddings would be logging noise dressed as a result — omitted on purpose.
- **No predictions / prediction error.** Added when the forward model lands.
- **Raw per-step JSONL + a separate export step** (stream to
  `experiment/logs/*.jsonl`, then compile to this replay JSON) is a documented
  future refinement. For v0.1 the writer emits one committed JSON directly — the
  goal is a working end-to-end artifact, not the logging pipeline.

---

## Changelog

Append-only. Each change to fields, types, ordering, or render params gets a
dated entry; the definitions above always describe the **current** version.

### v0.1 — 2026-07-07 — instinct provenance header fields (per-step contract unchanged)

- Added three **run-provenance** header fields — `instinct_version`,
  `instinct_manifest_hash`, `policy_source` — recording the exact preinstalled
  instinct (`experiment/seed_world/instinct.py`) that drove the run; see §2.6.
  They extend the `trajectory_source` discipline: `trajectory_source` records how
  poses were mechanically produced, these record which hard-coded (non-learned)
  behavior drove them.
- **No change to the per-step contract** — steps remain `pose{x,y,heading}` +
  `distances[n_rays]`. The new fields are header-only metadata and are nullable
  (`null` when a run records no instinct provenance).
- Motivated by an external-review point: the instinct/audit separation affects how
  data is generated and recorded, so the provenance must land in the contract
  **before** DINOv2/embeddings are added.
- `example_run.json` regenerated: **steps are byte-identical** to the previous
  version (same seed, same instinct, unchanged RNG draw order); only the three
  header provenance fields are added. The frontend needs no change.

### v0.1 — 2026-07-06 — new `trajectory_source` value (contract shape unchanged)

- `trajectory_source` may now be `"random_walk_with_slide"`, recording that poses
  come from the **collision-aware** random walk: the agent slides against walls and
  object edges (tangent projection) instead of ghosting through interior objects.
  The previous `"random_walk"` (boundary-clamp only) is retired; see §2.5.
- **No change to the contract shape** — steps are still `pose{x,y,heading}` +
  `distances[n_rays]`, header fields unchanged. Only *how poses are generated*
  changed, which is exactly what this field exists to record. `example_run.json`
  regenerated so the live site no longer shows the agent passing through objects.

### v0.1 — 2026-07-03 — initial replay contract

- One JSON object: `header` (schema_version, world, sensor, render, ray_ordering,
  trajectory_source) + `steps` array (step, pose{x,y,heading}, distances).
- `distances` are raw world units, `n_rays` long, ordered right/CW → left/CCW,
  rounded to ~3 decimals. Heading in radians.
- `render` carries the full `HorizonRenderer` parameter set so JS can reproduce
  the strip identically; god-view rays and strip are derived, never stored.
- **Deferred:** embeddings and predictions (added when the predictor exists);
  raw-JSONL logging + export step (future refinement).
