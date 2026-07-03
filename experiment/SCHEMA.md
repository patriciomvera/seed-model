# Percept Data Contract — SCHEMA v0.1

**Milestone:** Seed World Model **v0.1** — *ego-motion subtraction* (static 2D
world, single agent, one-step action-conditioned forward model of observation).

This is the versioned contract for the agent's perceptual output. It is the single
reference that both the **Python perception pipeline** (`seed_world/world.py`) and
the future **JS web replay** read from. If the two ever disagree, this document —
at its current version — is the authority, and the mismatch is a bug in whichever
side drifted.

This is a **living, versioned** document, not an eternal spec. The percept *will*
change across the project (surface attributes, ranges, added fields). Every such
change is recorded in the [Changelog](#changelog) as a dated, versioned transition.
Read the header version before trusting any field below.

Source of truth for v0.1: `experiment/seed_world/world.py` — the `Percept`
dataclass and `perceive()`. Field names, dtypes, and shapes here are copied from
that code, not paraphrased.

---

## 1. The frozen contract — `distances`

**The entire contract is one vector.** Everything a downstream consumer is
guaranteed is `Percept.distances`. This is what gets logged to JSONL and fed to the
perception module.

| Property | Value |
|---|---|
| Field | `distances` |
| Shape | `(n_rays,)` |
| dtype | `float64` (Python `float` / NumPy default) → JSON `number` (IEEE-754 double) |
| Units | **raw world units** — **NOT normalized** (see §4) |
| No-hit slots | filled with `no_hit_value` (see §3); in a closed world this is rare |
| Ordering | **right / CW edge → left / CCW edge of the FOV** (see below) |

Each element is the distance from the agent to the first surface its ray strikes —
**and nothing else**. Walls and objects are indistinguishable at this layer; there
is no surface-type field (see §4).

### 1.1 Ray ordering — READ THIS BEFORE RENDERING

> **`distances[0]` is the agent's RIGHTMOST ray. `distances[n_rays - 1]` is the
> LEFTMOST ray.** The vector runs right → left across the field of view.

Rays are bin-center sampled across the FOV. Ray `i` sits at angular offset (relative
to heading):

```
offset_i = -fov/2 + (i + 0.5) * (fov / n_rays)     # radians
```

So offsets increase with `i`, from the most negative (clockwise, the agent's
**right**) to the most positive (counter-clockwise, the agent's **left**). With the
standard math convention (0 rad = heading, positive = CCW), facing "east" the +y
side is the agent's left.

```
 index:     0        1        2      ...     n-2      n-1
 offset:  -fov/2 ....................  0  .................... +fov/2
 side:    RIGHT (CW)  <------------ heading ------------>  LEFT (CCW)
```

**The web visualization MUST respect this.** A first-person horizon strip whose
left screen edge is the agent's left must map `distances[0]` to the **right** of the
strip (or reverse the array before drawing). Plot the array left-to-right naïvely
and **the horizon renders mirrored** — a silent, plausible-looking failure that
flips left and right without any error.

---

## 2. Auxiliary / non-contract fields

`Percept` also carries the fields below. They are **debug / analysis only**, are
**NOT part of the frozen contract**, are **not** required in any log, and **may
change (or vanish) without a SCHEMA version bump**. Do not build the Python↔JS
boundary on them.

| Field | Shape | dtype | Meaning |
|---|---|---|---|
| `ray_angles` | `(n_rays,)` | `float64` | Absolute world angle of each ray, radians (`heading + offset_i`). Same right→left ordering. |
| `hit_mask` | `(n_rays,)` | `bool` | `True` where a real surface was struck within `max_range`. Lets analysis tell a genuine hit at `max_range` from a no-hit clip. |
| `hit_points` | `(n_rays, 2)` | `float64` | World `(x, y)` end point of each ray — the hit location, or the ray tip at `max_range` when nothing was hit. Used by the top-down debug renderer. |

---

## 3. Run metadata (must travel with the distance vector)

The distance vector is **uninterpretable on its own** — a value of `42.0` means
nothing without knowing the scale it was measured against. Any JSONL log of
`distances` MUST also carry the four fields below (sourced from the `Sensor` used
for the run). They define the scale and context of the numbers.

| Field | Type | Default | Why it must be logged |
|---|---|---|---|
| `max_range` | `float` | `1000.0` | The horizon cap. Sets the ceiling on any distance and the scale for downstream normalization. |
| `no_hit_value` | `float` | `= max_range` | The value written for a no-hit ray. Needed to recognize/handle sentinel slots. Defaults to `max_range` but is configurable, so it must be stated, not assumed. |
| `fov_deg` | `float` | `100.0` | Total field of view, degrees. With `n_rays`, fixes the angle of every ray (§1.1). |
| `n_rays` | `int` | `64` | Length of `distances`; the angular resolution. |

**These are logged per-run, never assumed**, precisely because they will differ
across experiments (a sweep may vary `max_range` or `n_rays`; `fov_deg` may change).
A reader that hard-codes today's defaults will silently misread tomorrow's logs.

### 3.1 Illustrative log record (shape only, not a locked schema)

The full JSONL transition schema (agent pose, action, next percept — the forward
model's training record) is a **separate future document**. What SCHEMA v0.1 fixes
is only the percept + the metadata needed to interpret it:

```json
{
  "meta": { "max_range": 1000.0, "no_hit_value": 1000.0, "fov_deg": 100.0, "n_rays": 64 },
  "distances": [12.34, 12.01, 11.88, "... n_rays raw world-unit floats, right→left ..."]
}
```

---

## 4. Design rationale

Why the contract is shaped this way — so a future reader understands the *reasoning*,
not just the format:

- **Raw units, not normalized.** The source emits ground-truth distances in world
  units. Normalization is a *point-of-use* transform (e.g. dividing by `max_range`
  for a network input) and belongs downstream, done explicitly by each consumer that
  needs it — **never baked into the source**. Reasons: (a) it keeps the logged data
  reversible and physically meaningful — you can always recover geometry, and change
  the normalization scheme later without re-generating data; (b) different consumers
  may want different scalings; (c) normalizing at the source would silently fold
  `max_range` into the numbers and destroy the ability to compare runs with different
  ranges. Logging `max_range` alongside (see §3) is what makes downstream
  normalization possible and honest.

- **Distance only, no surface type (v0.1).** The agent perceives a **1D horizon** — a
  Flatland inhabitant does not see shapes as shapes. Each ray yields distance and
  nothing more; walls and objects are distinguishable *only* by the geometry of the
  distance profile, not by any label. This is deliberate and central to the
  hypothesis: v0.1 tests whether predictive structure is bounded by the *geometry* of
  the percept. Handing the model a surface-type channel would leak exactly the
  structure the experiment is meant to measure. Surface attributes are a candidate for
  a **later** version — and will arrive as a versioned change here, not a silent one.

---

## Changelog

Changes to the contract are recorded here as dated, versioned transitions. The
frozen field definitions above always describe the **current** version; history
lives in this section. Add a new entry (do not rewrite old ones) for any change to
field names, types, shapes, units, ordering, metadata, or added/removed fields.

### v0.1 — 2026-07-03 — initial contract (Seed World Model v0.1, "ego-motion subtraction")

- Established the frozen contract: `distances`, shape `(n_rays,)`, `float64`, **raw
  world units**, no-hit slots = `no_hit_value`, ordering **right/CW → left/CCW**.
- Declared auxiliary non-contract fields: `ray_angles`, `hit_mask`, `hit_points`.
- Fixed the per-run metadata that must accompany the vector: `max_range`,
  `no_hit_value`, `fov_deg`, `n_rays`.
- Defaults at this version: `fov_deg=100.0`, `n_rays=64`, `max_range=1000.0`,
  `no_hit_value=max_range`.
- No surface-type / attribute channel (distance-only, by design).
