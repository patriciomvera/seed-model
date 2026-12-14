# FRAMING — Intellectual Positioning

**Status:** Intellectual framing — **paper-facing, stated with caveats.** Not code, not a
preregistered claim, not a result. This records *why the project is built the way it is*
and *how it positions against the field*, so the eventual paper can be written from a
committed stance rather than reconstructed after the fact.

**Where this sits.** `PREREGISTRATION.md` holds the falsifiable claims; `PROTOCOL.md`
holds north-star ambition that must **not** enter the papers as claims; **this document
holds the intellectual and citation positioning** that legitimately *frames* the empirical
work — the motivation and lineage a paper is allowed to state, provided it states its
caveats too. The maximal "imitate nature as a program" ambition stays in `PROTOCOL.md`;
here we keep only what survives a critical reviewer.

**Discipline.** Same as the rest of the repo: name the **function**, never the
phenomenology. A perceptual predisposition and a curiosity gradient are mechanisms, not
desires.

---

## 2026-07-03 — Ethological framing, and position vs the JEPA world-model frontier

### The central analogy: phylogeny frozen, ontogeny learned

The frozen encoder (DINOv2) is treated as the computational analog of an **innate,
phylogenetically pre-installed perceptual predisposition** — the ethological notion of
inherited structure: fixed action patterns, perceptual templates, imprinting biases
(Tinbergen, Lorenz). On this view experience does **not** build perception from scratch;
it **tunes and specializes a pre-given structure** to the particular world the organism
happens to encounter.

- **Frozen encoder = phylogeny** — the inherited "seed."
- **Learned world model = ontogeny** — the tuning of that seed to *this* world.

The name **Seed Model** reflects this distinction. A seed carries an inherited
structure. The soil and light it encounters shape the plant it becomes. In the
simulation, we ask how an organism's inherited capacities and individual
experience shape its behavior.

### Position vs the engineering frontier (position, do not disparage)

Recent JEPA-style world-model work splits precisely on the encoder question; the project
should be located against both poles — cited, differentiated, not dismissed:

- **DINO-WM (Zhou et al., 2024)** — predicts **frozen DINOv2 features** for zero-shot
  planning. This is the **nearest architectural neighbor** and must be cited and
  differentiated explicitly.
- **LeWorldModel (Maes et al., 2026; LeCun's group)** — deliberately trains
  **end-to-end from raw pixels**, with **no** pretrained encoder.

The frontier's stated motivation for its choices is **engineering parsimony /
computational elegance.** This project's motivation is **biological plausibility**: nature
bootstraps each organism from an **inherited base** rather than from scratch, so the move
is to *imitate that solution* rather than to search for a novel one.

**The differentiator from DINO-WM is not the architecture — it is the question.** The
architecture is shared (frozen encoder + latent feature prediction). DINO-WM does
**planning / control**; this project studies the **emergence of self/world individuation
and grounding — before names, before tasks.** *Same mechanism, different scientific
question.*

**Anchor the contribution in the grounding question, not in the encoder choice.** The
encoder choice could age — the field may swing from frozen to trained encoders, or back —
and a contribution pinned to "we used a frozen encoder" ages with DINO-WM. A contribution
pinned to "we study how a situated agent comes to individuate self from world" is robust
to that swing. Frozen-vs-trained is a fashion; the grounding question is not.

### Intellectual lineage (the real differentiator)

The genealogy is **ethology and evolutionary biology**, not computational cognitive
science + control. That is the actual novelty of *stance*, and the lineage to draw on when
writing:

- **Tinbergen & Lorenz** — innate predispositions; inherited perceptual and behavioral
  structure.
- **von Holst & Mittelstaedt** — corollary discharge / reafference. Note: this is
  **exactly the ego-motion-subtraction mechanism already in v0.1** — present in the
  architecture because **nature pre-installs it**, not for coding convenience. The framing
  only names the ancestry of a mechanism that is already there.
- **von Uexküll** — *Umwelt*: the organism's world as delimited by its sensory apparatus.
  The **distance-only horizon strip is a literal illustration of Umwelt** — the Flatland
  inhabitant accesses not *the plane* but its *Umwelt of lines*. The agent's world is not
  the world; it is what its sensor makes available.
- **Meijer** — communication across distinct Umwelten (already in the bibliography /
  acknowledgments).

**Literary throughline:** *Flatland* as the Umwelt made concrete — the visualization is
not illustration for its own sake but the Umwelt rendered visible.

### Three defense caveats (record honestly, so the framing survives an ethologically-sophisticated reviewer)

1. **Origin / richness gap — name it before a reviewer does.** The innate biological prior
   is **genomic**: low-level developmental biases, compressed by evolution. DINOv2's prior
   comes from **optimization over human-curated, human-labeled images** and carries
   **high-level semantic structure**. The analogy holds at the level of **function** (a
   perceptual predisposition that experience tunes) but is **asymmetric in origin and
   richness**. — *Paradox worth stating:* v0.1's **distance-only** input engages *less* of
   DINOv2's rich semantic prior, which makes the ethological analogy **cleaner in v0.1**
   (the encoder used as a low-level perceptual bias) than in **v0.2**, where tiered visual
   content invokes exactly the category structure that widens the gap.

2. **Post-Lehrman maturity — a predisposition that channels development, not rigid
   innatism.** Use the mature ethological vocabulary: constant
   **predisposition × experience interaction** (Lehrman's critique of naive innatism),
   never innate-vs-learned as a dichotomy. The frozen encoder is a **channel** that
   development runs through, not a fixed destiny.

3. **Not over-attributing — the standing epistemic discipline.** A curiosity gradient (see
   `PROTOCOL.md`, agent-motivation entry) or a tuned perceptual prior is a **functional
   mechanism**, not a desire and not a homunculus. The same rule that keeps "alive,"
   "conscious," and "wants" out of the empirical claims holds here: name the function,
   never the phenomenology.

### Placement — what is paper-legitimate vs north-star

- **Legitimate for the paper (empirical framing).** The ethological framing *as
  motivation* and the *citation lineage above*, **stated with the three caveats.** This is
  allowed to shape how the paper introduces and positions the work.
- **North-star only (`PROTOCOL.md`).** The larger ambition of **"imitate nature as a
  program."** It informs direction; it does not enter a paper as a claim.
- **Serves both paper and public site.** The **von Uexküll / Umwelt ↔ visualization
  bridge**: the distance-only horizon strip is the Umwelt made concrete — good for the
  paper's exposition and for the site's first-glance intuition.

---

*Note on citations:* the references above (DINO-WM; LeWorldModel; the ethology lineage) are
recorded here as the intended positioning for the paper; exact bibliographic details are
to be confirmed at write-up.

---

## 2026-07-07 — Shared encoder: alignment by inheritance vs emergent consensus

A framing trap to name before it can bite the **multi-agent / lexical-consensus line**
(v0.4+). All agents read the world through the **same frozen encoder** — the shared,
inherited perceptual apparatus (the phylogeny "seed" above). This does **not** break each
agent's locality: sharing the *apparatus* gives no agent access to another's state (the
locality argument lives in `INSTINCT.md`, 2026-07-07 shared-encoder entry).

The trap is interpretive. When agents that share an encoder **converge** — behave or
represent alike — that convergence is, by default, **alignment by shared predisposition**:
they *started* aligned because they were built with the same perceptual bias. It is **not**
**emergent social consensus** — agreement *reached through interaction* — unless the
shared-encoder null is first ruled out. Reporting shared-inheritance convergence as
"emergent agreement" would be the social-science analogue of the over-attribution error the
three caveats above already guard against: naming a mechanism (common inheritance) as a
richer phenomenon (consensus) it has not earned.

**Discipline for the eventual paper:** any "the agents converged / agreed" claim must
positively exclude the shared-encoder explanation before it may be called emergent or
social. Cross-linked to the operational rule in `INSTINCT.md`; recorded here because it is
**paper-facing positioning** for the lexical-consensus work, not an architectural
constraint.
