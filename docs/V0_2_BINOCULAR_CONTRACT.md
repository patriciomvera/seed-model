# V0.2 â€” Binocular Body and Perceptual Contract

**Status:** Pre-implementation design contract. This document fixes the inherited physical
and sensory morphology of the v0.2 agent before its implementation. It is **not** a
pre-registration, an empirical hypothesis, a result, or evidence that binocular information
will improve prediction.

**Date:** 2026-07-21

**Last amended:** 2026-07-25 (§17 — control naming and inferential scope; amends §9 and §12)

**Relationship to the program documents.** `V0_2_SCOPE.md` defines the scientific boundary
and phased workflow of v0.2. This document resolves the previously open binocular-body
contract needed to implement Phase 1. The frozen v0.1 `PREREGISTRATION.md` remains historical
and unchanged. The future `V0_2_PREREGISTRATION.md` will define controls, thresholds, sensitivity
analyses, and decision rules; it must not redefine the primary morphology after results are
inspected.

---

## 1. Purpose

v0.2 gives the Seed a physical body and two first-person perceptors. The design follows the
minimal Flatland analogy of a small worm-like organism with two eyes on its anterior arc:
the body has a front defined by its heading, the eyes are rigidly attached to that front,
and the entire morphology translates and rotates as one unit.

The purpose of this contract is to answer, before code exists:

1. What is the physical body?
2. Where are the two perceptors located?
3. Where does each perceptor point?
4. What region is binocular and what region is peripheral?
5. Which quantities are fixed, derived, configurable, or still open?
6. Which invariants must the later Python implementation satisfy?

The morphology is an inherited condition of the agent. It is not learned and must not be
described as emergent.

---

## 2. Fixed design decisions

| Property | Primary v0.2 decision |
|---|---:|
| Body geometry | Physical disc |
| Body diameter | Configurable parameter \(D>0\) |
| Default diameter | \(D=1.0\) world unit |
| Body radius | \(r=D/2\) |
| Number of perceptors | Two |
| Interocular distance | \(b=0.5D\) |
| Eye placement | On the anterior body arc |
| Eye axis orientation | Radially outward, \(\pm 30^\circ\) from body heading |
| FOV per eye | \(120^\circ\) |
| Rays per eye | \(77\) |
| Nominal total panorama | \(180^\circ\) |
| Nominal frontal binocular overlap | \(60^\circ\) |
| Nominal monocular periphery | \(60^\circ\) on each side |
| Eye motion | None; rigid and body-fixed |
| Sampling | Simultaneous and synchronized |
| Raw signal | First-surface metric distance per ray |
| Surface identity | Not available to the agent |

`0.5D` is the primary morphology selected **a priori** â€” a mid-range starting geometry,
fixed by argument and not by running experiments until a favorable separation is found
(impracticable, and a garden-of-forking-paths besides). It is not a hyperparameter
to be chosen by inspecting which separation produces the most favorable dynamic-world result.
Whether it works is what the data decide; if it is a poor choice, it is replaced by another,
not tuned into looking good.

---

## 3. Coordinate and body-frame conventions

The world retains the v0.1 mathematical convention:

- World coordinates are two-dimensional.
- Heading \(\theta=0\) points along world \(+x\).
- Positive angles rotate counter-clockwise.
- The body center is \(\mathbf p=(x,y)\).

The body-fixed unit vectors are:

\[
\mathbf h=(\cos\theta,\sin\theta)
\]

\[
\mathbf l=(-\sin\theta,\cos\theta)
\]

where \(\mathbf h\) points toward the anatomical front and \(\mathbf l\) points toward the
agent's anatomical left.

In this document, "anterior" or "upper" always means **forward relative to the body**. It
does not mean north or positive \(y\) in the world. Turning the agent turns its body, eyes,
and visual axes together.

---

## 4. Physical body contract

The v0.2 agent occupies a closed disc:

\[
\mathcal B(\mathbf p,r), \qquad r=\frac{D}{2}.
\]

`D` is a real physical and collision parameter, not a virtual scale used only to position
the eyes. Therefore:

- The complete disc must remain inside the world boundary.
- The disc may not overlap any solid object.
- Spawn validation must check the full body, not only its center.
- Translation must use swept-disc collision detection.
- Collision response may preserve tangential sliding, but it must operate on the disc rather
  than reuse a point-agent clearance approximation.
- Rotation in place does not change the occupied region because the body is circular.
- Numerical contact tolerance remains distinct from body radius.

For a rectangular world without interior objects, a valid center must satisfy at least:

\[
r+\varepsilon_c \le x \le W-r-\varepsilon_c,
\]

\[
r+\varepsilon_c \le y \le H-r-\varepsilon_c,
\]

where \(\varepsilon_c\) is a small numerical contact tolerance. For interior polygons, the
minimum distance from the body center to every solid surface must be at least
\(r+\varepsilon_c\), with the center outside the solid interior.

The conceptual collision geometry is equivalent to moving a point through configuration
space after expanding solid obstacles by \(r\) and insetting the outer boundary by \(r\).
The implementation may use an equivalent robust method, but it must satisfy the same
invariants.

---

## 5. Eye placement

The two eyes lie on the anterior circumference of the disc. Their straight-line separation
is the chord:

\[
b=0.5D.
\]

The lateral offset of each eye is therefore:

\[
s=\frac{b}{2}=0.25D.
\]

Because each eye lies on the circumference, its forward offset is:

\[
f=\sqrt{r^2-s^2}
=\sqrt{\left(\frac{D}{2}\right)^2-\left(\frac{D}{4}\right)^2}
=\frac{\sqrt{3}}{4}D
\approx 0.4330127D.
\]

The eye origins are:

\[
\mathbf p_L=\mathbf p+f\mathbf h+s\mathbf l,
\]

\[
\mathbf p_R=\mathbf p+f\mathbf h-s\mathbf l.
\]

With the default \(D=1.0\):

| Derived quantity | Value |
|---|---:|
| Body radius | `0.5` |
| Interocular distance | `0.5` |
| Forward eye offset | `0.4330127` |
| Left eye lateral offset | `+0.25` |
| Right eye lateral offset | `-0.25` |

The eye positions are derived from `diameter` and `interocular_ratio`; they must not be
stored as independent mutable values that can silently become inconsistent.

---

## 6. Eye axes, overlap, and periphery

The radial angle of each eye anchor relative to the body heading is:

\[
\alpha=\arcsin\left(\frac{s}{r}\right)
=\arcsin\left(\frac{b}{D}\right)
=30^\circ.
\]

The primary visual axes are therefore:

\[
\theta_L=\theta+30^\circ,
\qquad
\theta_R=\theta-30^\circ.
\]

Each eye has a \(120^\circ\) field of view, symmetric about its own visual axis. Expressed
relative to body heading:

| Eye | Nominal angular interval |
|---|---:|
| Left | \([-30^\circ,+90^\circ]\) |
| Right | \([-90^\circ,+30^\circ]\) |

This yields:

- A nominal combined panorama of \([-90^\circ,+90^\circ]\), or \(180^\circ\).
- A frontal binocular overlap of \([-30^\circ,+30^\circ]\), or \(60^\circ\).
- A left monocular periphery of \((+30^\circ,+90^\circ]\), or \(60^\circ\).
- A right monocular periphery of \([-90^\circ,-30^\circ)\), or \(60^\circ\).

These are geometric FOV intervals. With bin-center ray sampling, the exact interval edges
are not sampled, matching the established v0.1 convention.

The divergent, wide-panorama / modest-frontal-overlap morphology is a deliberate a-priori
choice: a familiar prey-like, laterally oriented geometry with a broad field and limited
binocular overlap. It is an intuitive starting body, not a claim that it is
optimal. The frontal overlap is a fixed morphological focus, not learned attention, active
gaze, vergence, or accommodation.

---

## 7. Raw binocular perceptual contract

At time \(t\), both eyes sample the same world state and the same body pose. No world or
agent update may occur between the left and right casts.

Each eye returns only a one-dimensional distance horizon:

\[
\mathbf d_L\in\mathbb R^{N},
\qquad
\mathbf d_R\in\mathbb R^{N},
\]

where the ray count is fixed at:

\[
N=77.
\]

Across an exact \(120^\circ\) FOV, the angular width per bin is:

\[
\Delta\phi=\frac{120^\circ}{77}\approx1.5584416^\circ.
\]

This differs by approximately \(0.26\%\) from the v0.1 value of
\(100^\circ/64=1.5625^\circ\) per ray. The contract prioritizes an exact \(120^\circ\) FOV
and records the small, fixed resolution difference rather than silently changing the FOV.
For each eye:

- Rays use bin-center sampling.
- Values are distances in world units to the first visible surface.
- Walls and objects are indistinguishable in the agent-facing signal.
- Ray values are ordered from the eye FOV's clockwise/right edge to its
  counter-clockwise/left edge.
- `max_range` and `no_hit_value` follow one shared configuration.
- Left and right channels have identical resolution and numeric conventions.

The eye identity and order are structural and never inferred:

\[
\texttt{BinocularPercept}=(\texttt{left},\texttt{right}).
\]

Debug information such as absolute ray angles, hit points, entity IDs, object IDs, or
god's-eye geometry must remain outside the agent-facing numeric contract.

---

## 8. Representation and fusion boundary

The v0.2 perception stack retains the standing methodological boundary:

1. Cast the left and right distance strips independently.
2. Render or transform each strip through the same deterministic per-eye pipeline.
3. Apply the same shared, frozen DINOv2-small encoder separately to both eyes.
4. Preserve ordered latents \((\mathbf z_L,\mathbf z_R)\), each 384-dimensional.
5. Fuse only after encoding, inside the learned forward-model path.

For the primary fixed morphology, interocular distance is **not** supplied numerically to
the predictor. It is implicit in the frozen sensor geometry and recorded in the morphology
manifest. The learned predictor receives the ordered eye latents and the registered action
input; explicitly conditioning one shared predictor on morphology parameters would be a
separate, preregistered cross-morphology design.

The primary contract does **not** provide:

- A hand-computed disparity map.
- A triangulated depth channel.
- Surface or entity labels.
- A fused god's-eye representation.
- Information from the other side of an occluding surface.
- Memory, optical flow, velocity, or temporal history.

The two raw eyes, their positions, orientation, synchronization, left/right ordering, and
shared encoder are inherited or hard-coded. Only learned weights that make use of relations
between \(\mathbf z_L\) and \(\mathbf z_R\) may later be described as learned binocular use,
subject to the preregistered controls.

---

## 9. Primary morphology versus later controls

The first implementation and initial morphological characterization use exactly:

\[
D=1.0, \qquad b=0.5D, \qquad \alpha=30^\circ,
\qquad \mathrm{FOV}_{eye}=120^\circ.
\]

The morphology is not selected by a pre-result sweep. The following remain legitimate as
**preregistered post-primary controls or sensitivity analyses**:

- Alternative separations such as `0.25D` and `0.75D`.
- A **duplicated-channel capacity control** — *emitted* in `discovery_small_v1`. The tagged
  zero-separation intervention `interocular_ratio = 0` with `eye_placement = "colocated"`.
  Under the radial derivation of §5/§6 this forces \(b=0\), \(s=0\), \(\alpha=0^\circ\), and
  \(f=r=0.5D\), so both eye origins coincide at \(\mathbf p+r\mathbf h\) on the body axis.
  The pipeline still performs **two coincident casts** — one per eye, from the same origin
  along the same axis — which deterministically yield bit-identical strips and latents. No
  cast is copied. Union panorama is \(120^\circ\), not \(180^\circ\). Channel count, left/right
  ordering, and per-channel dimensionality are unchanged, so this arm isolates model-facing
  input dimensionality and downstream parameter capacity without supplying a second view.
  **Superseded wording (2026-07-21), retained for provenance:** this bullet previously read
  *"one central monocular cast from \(\mathbf p+f\mathbf h\), aligned with body heading, is
  copied into both encoder and fusion branches."* That description is wrong in two respects —
  the origin is \(\mathbf p+r\mathbf h\), **not** \(\mathbf p+f_{\text{primary}}\mathbf h\),
  and the identical channels arise from two coincident casts rather than from a copy. It is
  superseded by the paragraph above and by §17.
- A **co-located divergent control** — **reserved; not emitted** in `discovery_small_v1`.
  Both eye origins are placed at the primary mean anterior position
  \(\mathbf p+f_{\text{primary}}\mathbf h\), with
  \(f_{\text{primary}}=\tfrac{\sqrt3}{4}D\approx0.4330127D\), while their axes remain at
  \(\pm30^\circ\) and their FOVs remain \(120^\circ\) — so the primary \(180^\circ\) union
  panorama, orientations, synchronization, two-cast pipeline, and channel structure are all
  preserved, and the left and right observations remain distinct in non-degenerate scenes.
  It removes only the lateral displacement of the eye origins. It **must not** be obtained by
  setting `interocular_ratio = 0` in the radial derivation, because that derivation also
  forces \(\alpha=0^\circ\) and \(f=r\); it requires an explicitly tagged control intervention
  that holds eye-axis orientation, forward anchor, panorama, and channel structure fixed. Both
  origins then lie *inside* the body disc, since \(f_{\text{primary}}<r\). That is a deliberate
  experimental exception to the §5 anterior-arc placement rule, permissible because this is a
  control sensor geometry rather than a claim about the primary physical eye placement; the
  agent disc is excluded from `World` (§12, Physical validity), so the internal origins create
  no self-hits. See §17.
- A **convergent-eye variant** â€” eyes angled inward for a larger frontal binocular overlap
  (the predator-type body). This is the deliberate contrast to the primary divergent
  morphology and is retained in the reserve set specifically because the **near field** was
  the conceptual origin of adding binocularity (disambiguating object from wall). Without it
  in the control set, the program could not later even ask whether a higher-overlap body
  would have disambiguated the near field better. It is coverage, not a prediction that it
  wins.
- Monocular, ablation, misalignment, FOV, and resolution controls.

All of these must be:

- Defined in `V0_2_PREREGISTRATION.md` before they are executed.
- Run only after the initial `0.5D` characterization specified by this contract.
- Reported as controls or sensitivity analyses, not as a mechanism for retroactively
  replacing the primary morphology.
- Matched on body diameter, poses, actions, layouts, sampling time, encoder, and downstream
  capacity wherever the comparison requires it.

Any later separation analysis must state whether it varies **separation alone** while
holding eye-axis orientation fixed, or varies an entire radial-eye morphology in which
orientation changes with anchor position. Those are different interventions and must not
be pooled under one label.

**Note on the monocular control.** The v0.2 monocular reference nearly matches v0.1's per-ray
angular resolution (within approximately \(0.26\%\)) but **not** its aperture: one v0.2 eye
spans \(120^\circ\), whereas the v0.1 eye spanned \(100^\circ\). It is therefore a
*near-resolution-matched, wider-aperture* reference, not a bit-identical v0.1 eye. Any
comparison must name that difference rather than treat the monocular condition as v0.1
itself.

---

## 10. Morphology manifest and replay provenance

The implementation must expose a serializable morphology configuration whose derived
values are computed deterministically. At minimum it records:

```yaml
body_shape: disc
diameter: 1.0
interocular_ratio: 0.5
eye_placement: anterior_arc
eye_axis_mode: radial
eye_fov_deg: 120.0
n_rays_per_eye: 77
sampling: bin_center
synchronization: simultaneous
signal: first_surface_metric_distance
left_right_order: [left, right]
```

The committed machine-readable manifest must include the final ray count and all remaining
perception constants. Its canonical serialized content receives a SHA-256 hash. Every replay
header must record at least:

- Manifest version.
- Morphology-manifest SHA-256.
- Body diameter and derived radius.
- Interocular ratio and derived distance.
- Eye-axis offsets.
- FOV and ray count per eye.
- Sampling convention.
- World/layout identity and relevant manifest hashes.

The hash makes a change of body or sensors visible as a change of experimental condition.

---

## 11. Implementation responsibilities to map into Python

This document fixes responsibilities before filenames. The next design step will map each
responsibility to the smallest coherent set of `.py` modules:

| Responsibility | Required behavior |
|---|---|
| Morphology configuration | Validate primary parameters and derive radius, eye anchors, axes, overlap, and manifest fields |
| Body pose | Transform body-fixed eye geometry into world coordinates |
| Disc collision | Validate spawns; perform swept-disc contact and tangential sliding |
| Per-eye raycasting | Cast from arbitrary eye origin and eye axis using the shared surface geometry |
| Binocular sampling | Produce synchronized ordered left/right percepts |
| Representation | Render and encode each eye independently with shared frozen weights |
| Replay/provenance | Serialize the morphology contract and hash into every replay |
| Debug rendering | Show body, eye anchors, axes, rays, overlap, and collision envelope to the researcher only |
| Tests | Enforce every geometric, physical, ordering, locality, and determinism invariant below |

No implementation module may independently re-derive morphology using separate constants.
There must be one authoritative configuration and one deterministic derivation path.

---

## 12. Mandatory implementation invariants

The later Python implementation is admissible only if automated tests demonstrate all of
the following.

### Configuration

- `diameter > 0`.
- `0 <= interocular_ratio <= 1`; `0` is permitted only for an explicitly tagged
  zero-separation control (`eye_placement = "colocated"`), not as the primary morphology.
  Under the single radial derivation, that tagged intervention **is the duplicated-channel
  capacity control** (§9, §17) — it is **not** the co-located divergent control, which the
  radial path cannot express. `colocated` is a preserved legacy identifier for the
  duplicated-channel arm and is not renamed (§17).
- The primary value is exactly `interocular_ratio == 0.5`.
- Both eyes share FOV, resolution, range, sentinel, and sampling convention.
- The primary and matched two-eye controls use exactly `77` rays per eye.

### Geometry

- \(\|\mathbf p_L-\mathbf p\|=\|\mathbf p_R-\mathbf p\|=D/2\) within tolerance.
- \(\|\mathbf p_L-\mathbf p_R\|=0.5D\) within tolerance.
- Eye anchors are mirror-symmetric about the heading axis.
- The primary eye-axis offsets are exactly \(\pm30^\circ\) within tolerance.
- Translating the body translates both eye origins identically.
- Rotating the body rigidly rotates both origins and both eye axes around the center.
- Changing \(D\) scales the body and eye separation without changing any angle.

### Physical validity

- The complete disc remains inside the world and outside all solid objects after every move.
- A spawn that admits the center but intersects a surface is rejected.
- Collision tolerance is not substituted for body radius.
- Sliding never penetrates walls, polygon edges, vertices, or corners.
- The agent's own body disc is **not** a surface for its own eyes; no eye ray returns a hit
  on the body it is mounted on.
- Identical initial state, actions, configuration, and RNG seeds reproduce identical poses
  and percepts.

### Perception and locality

- Left and right casts observe the same simulation time.
- The output order is always `(left, right)`.
- Each eye returns exactly `77` distances in the established clockwise-to-counter-clockwise
  order.
- Entity IDs and debug fields cannot enter the encoder, predictor, or policy path.
- No disparity or depth feature is computed by the environment.
- The same frozen encoder instance or bit-identical shared weights process both eyes.

### Provenance

- Every derived configuration is serializable deterministically.
- Any change in a manifest-bearing morphology field changes its content hash.
- Every replay contains and verifies the morphology-manifest hash before use.

---

## 13. Non-claims and explicit exclusions

This contract does not claim that:

- Two eyes will improve predictive performance.
- The agent has learned binocularity.
- Metric depth emerges from binocular disparity.
- A frontal overlap constitutes attention or focus in a cognitive sense.
- The chosen morphology is zoologically average or optimal.
- The morphology will transfer unchanged to a physical robot.

The design is biologically inspired but not a zoological average. `D`-relative geometry is
chosen because it is scale-consistent, simple, auditable, and implementable in Flatland.

Active eye movement, independent eye control, vergence, accommodation, foveation, learned
gaze, memory, velocity sensing, and non-distance surface attributes are out of scope for this
contract.

---

## 14. Remaining decisions before implementation freeze

The following are intentionally unresolved and must be settled before their corresponding
code contract is frozen. All are finishing detail: none changes the fixed morphology above,
and none is a question to answer by argument now.

1. **Strip rasterization.** Confirm the per-eye distance-strip dimensions and normalization
   passed to the frozen encoder.
2. **Fusion architecture.** Concatenation is the minimum admissible candidate, but the exact
   learned fusion module is not fixed here.
3. **Disc-collision algorithm.** Select and document a robust algorithm that satisfies the
   configuration-space contract and tangential-sliding invariants.
4. **Machine-readable schema.** Fix manifest name, schema version, canonical serialization,
   and hash procedure.
5. **Control sequencing.** Encode in `V0_2_PREREGISTRATION.md` the exact post-primary order,
   matching rules, and decision role of monocular, alternative-separation, and
   convergent-eye controls.

These open decisions do not alter the fixed morphology above.

---

## 15. Documentation coherence status

`V0_2_SCOPE.md` has been amended prospectively and no longer states that Phase 1 selects the
interocular separation through a sweep. The coherent program-level statement is:

> Phase 1 first characterizes the a priori v0.2 morphology at \(b=0.5D\). Alternative
> separations, FOVs, and resolutions are preregistered post-primary controls or sensitivity
> analyses; they cannot replace the constitutive morphology retrospectively.

The `V0_2_SCOPE.md` binocular provenance table remains valid: two eyes, their body-relative
placement, orientation, FOV, synchronization, ordering, and shared encoder are inherited or
hard-coded; only the trained use of relations between the two channels can be learned.

---

## 16. Exit from design to code

This contract is ready to generate the Python module plan once the five remaining decisions
in Section 14 are either resolved or assigned to explicitly separate follow-on contracts.
The implementation must be derived from this document; if code and contract disagree, the
difference is corrected before experimental data are inspected and recorded as a design
amendment.

The body now has a precise minimal meaning:

> A physical disc of configurable diameter \(D\), carrying two synchronous distance
> perceptors on its anterior arc, separated by \(0.5D\), directed \(30^\circ\) outward on
> each side, and jointly exposing a \(180^\circ\) panorama with a \(60^\circ\) frontal
> binocular overlap.

---

## 17. Amendments

### 2026-07-25 — Amendment: control naming and inferential scope

**What this amendment does and does not touch.** It changes *terminology* and the *claims
licensed* by an already-emitted comparison. It changes **no** geometry, **no** parameter, and
**no** artifact. `discovery_small_v1` is unchanged, the primary morphology is unchanged, and
its manifest hash remains
`2746ea7a6f309124a12275f6633e74170973dc4854e6cd53335b09576278a366`. This amendment supersedes
the 2026-07-21 duplicated-channel wording in §9 and clarifies the §12 configuration invariant;
both locations carry a pointer here.

#### 17.1 The emitted zero-separation arm is the duplicated-channel capacity control

The arm tagged `interocular_ratio = 0`, `\alpha = 0^\circ` emitted in `discovery_small_v1` is
the **duplicated-channel capacity control**. It is **not** the co-located divergent control and
must not be described as such in active documentation or docstrings.

Its identical left/right observations are produced by **two coincident casts**, not by a copied
cast: `binocular.sample_binocular` unconditionally casts once per eye, and at
`interocular_ratio == 0` the two derived eye specs coincide exactly in both origin and axis, so
the two independent casts are deterministically bit-identical. There is no copy step and no
axis special-casing anywhere in the derivation path.

#### 17.2 Exact geometric consequence of `interocular_ratio: 0.5 → 0.0`

Under the radial derivation of §5/§6 the lateral offset, the eye axis, and the forward anchor
are *jointly* derived from `interocular_ratio`. Changing it therefore changes more than the
interocular separation.

For the **primary** morphology:

- body radius \(r=D/2\);
- full interocular baseline \(b=0.5D\);
- lateral offset per eye \(s=b/2=D/4\);
- eye axes \(\alpha=\pm30^\circ\);
- forward anchor
  \[
  f_{\text{primary}}=\sqrt{r^2-s^2}=\frac{\sqrt3}{4}D\approx0.4330127D;
  \]
- effective union panorama \(180^\circ\).

For the **duplicated-channel capacity control**:

- \(b=0\), \(s=0\), \(\alpha=0^\circ\), \(f=r=0.5D\);
- effective union panorama \(120^\circ\);
- the two strips and the two latents are identical bit-for-bit.

The duplicated sensor origin therefore sits approximately

\[
0.5D-0.4330127D=0.0669873D
\]

farther forward, relative to the body center, than the primary mean anterior position.

#### 17.3 The five bundled differences

The primary-versus-duplicated comparison bundles **five** geometric or informational
differences:

1. interocular separation and the resulting parallax;
2. eye-axis orientation;
3. effective panorama: \(180^\circ\) versus \(120^\circ\);
4. inter-channel diversity: distinct versus identical observations;
5. eye-origin longitudinal position: the duplicated origins are approximately \(0.0669873D\)
   farther forward.

**Channel capacity is not a sixth changing difference.** The comparison holds constant the
number of channels, the left/right channel ordering, the dimensionality of each channel
(\(384\)-d per eye), and the total model-facing input dimensionality. If Stage B applies the
same downstream architecture and training protocol to both arms, downstream parameter count is
held constant too.

Accordingly the duplicated arm is a **valid capacity-matched control**: it can reject the
explanation that an advantage appears merely because the model receives two channels or a
larger model-facing input. It does **not** isolate interocular separation.

#### 17.4 Inferential scope

> Any primary-over-duplicated advantage is evidence for a benefit of the tested full binocular
> morphology package relative to the duplicated-channel capacity control. It is **not**
> evidence for a causal effect of interocular separation alone.

Such a result cannot initially be attributed specifically to parallax, to eye-axis divergence,
to the wider panorama, to inter-channel diversity, or to forward sensor placement. Nothing
about `discovery_small_v1` changes; only the claims licensed by the existing comparison do.

#### 17.5 Reserved: the co-located divergent control

The **co-located divergent control** remains reserved and was **not** emitted in
`discovery_small_v1`. Its required geometry is specified in §9. It is not implemented,
instantiated, hashed, or generated by this amendment.

#### 17.6 Canonical condition table

| Condition | Eye origins | Axes | Union panorama | Interocular parallax | Channels | Dataset status |
|---|---|---:|---:|---|---|---|
| **Primary binocular** | Laterally separated on the anterior arc; mean forward anchor \(f_{\text{primary}}\) | \(\pm30^\circ\) | \(180^\circ\) | Yes | Distinct | Emitted in `discovery_small_v1` |
| **Co-located divergent control** | Both at \(\mathbf p+f_{\text{primary}}\mathbf h\) | \(\pm30^\circ\) | \(180^\circ\) | No lateral baseline | Distinct | Reserved; not generated |
| **Duplicated-channel capacity control** | Both at \(\mathbf p+r\mathbf h\) | \(0^\circ\) | \(120^\circ\) | No | Identical | Emitted in `discovery_small_v1` |

Canonical comparisons:

- **Primary vs duplicated** — full binocular morphology package versus capacity-matched
  duplicated input.
- **Primary vs co-located divergent** — lateral separation and the resulting parallax, with
  axes, panorama, forward anchor, and channel structure held fixed.
- **Co-located divergent vs duplicated** — a *compound* contrast involving eye-axis divergence,
  panorama, inter-channel diversity, and forward-anchor position. It must **not** be labelled a
  pure panorama effect.

#### 17.7 Vocabulary and prohibited descriptions

Active editable documentation and docstrings use exactly three names: `primary binocular`,
`duplicated-channel capacity control`, `co-located divergent control`. `co-located control`
without the qualifier *divergent* is not used, because both non-primary conditions are
spatially co-located in different ways.

The duplicated condition is **not** called a parallax control, the co-located divergent
control, or a separation-isolating control. The future divergent condition is **not** called a
simple `interocular_ratio = 0` arm.

#### 17.8 Preserved legacy identifiers

The string `colocated` predates this amendment and is embedded in executable identifiers, in
schema fields, and in hashed artifacts. It is **not** renamed: `eye_placement` is a hashed
morphology-manifest field, and it is also part of the canonical core hashed into every
`transition_id`, so renaming it would invalidate every emitted transition identifier and every
morphology-manifest hash.

Wherever it appears — as the `eye_placement` value, the arm name `colocated`, the
`colocated_payload.npz` / `colocated_provenance.json` filenames, or the
`morphology_manifest_sha256`
`33dae11d3a40de5f2ce07ec61c6f3a12705dd37de5997ecad219f4345b4ccd47` — the canonical
interpretation is now exactly one thing: **the duplicated-channel capacity control**.

#### 17.9 Dataset status of record

- `discovery_small_v1` contains **only** the primary and duplicated arms (3,200 transitions
  each).
- The co-located divergent arm was **not** generated.
- The primary morphology did **not** change.
- The primary morphology manifest hash remains
  `2746ea7a6f309124a12275f6633e74170973dc4854e6cd53335b09576278a366`.