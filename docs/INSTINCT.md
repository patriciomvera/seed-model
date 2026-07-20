# INSTINCT — What May Be Pre-Installed (Design Law for `instinct.py`)

**Status:** Architectural design law — **a binding constraint on code**, not an empirical
claim, not a result, not a preregistered hypothesis. This document governs *what may enter
`instinct.py`*: the pre-installed, hard-coded behavioral rules the agent is born with. It
is enforceable by reading the code, not by running a test.

**Where this sits.** `PREREGISTRATION.md` holds the falsifiable claims; `PROTOCOL.md`
holds north-star ambition that must not enter the papers as claims; `FRAMING.md` holds the
paper-facing intellectual positioning. **This document is different in kind from all
three**: it is neither a claim nor an aspiration but a **standing constraint on the
architecture** — the constitution for the instinct substrate. It stays deliberately
separated from empirical claims: what the code is *allowed* to contain is an engineering
discipline, decided in advance, so that no result later rests on structure we quietly
built in.

**Note on the file it governs.** `instinct.py` **does not exist yet** in v0.1. This
document is written *first*, on purpose: the discipline must be settled before the
substrate is built, because the whole value of an explicit instinct layer is lost the
moment a rule is admitted without passing the test below. When `instinct.py` is created,
it is created under this law.

**Two substrates, kept apart (see `PROTOCOL.md`, two-kinds-of-emergence entry).**
`instinct.py` is the substrate of **emergence from rules** — fixed local rules that, across
many agents, produce collective complexity no single agent contains. The **learned world
model** is the substrate of **emergence from learning** — structure that appears because
the agent learns from its own prediction error. Keeping the two substrates physically
separate is a design strength; this document guards the boundary from the instinct side.

**Discipline.** Same as the rest of the repo: name the **function**, never the
phenomenology. "Instinct" here means a pre-installed rule, not a drive, an urge, or a want.

---

## 2026-07-06 — The inclusion test: what may enter `instinct.py`

Every candidate instinct rule must pass **both** gates before it may be hard-coded. The
first gate keeps us honest about *what we are claiming to observe*; the second keeps the
architecture open to *what we hope to observe later*. A rule that fails either does not
belong in `instinct.py`.

### Gate 1 — the honesty criterion (anti-self-deception)

> **Is this something the agent does that could have been *learned*, but we
> *pre-installed*?**

If yes, it is suspect and must be justified explicitly, because pre-installing something
learnable **smuggles in the very structure the program claims emerges**. H1 is a claim
about structure that appears through learning (self/world individuation, grounding, tuned
ego-motion subtraction — see `PREREGISTRATION.md`). Every capacity we hard-code is a
capacity we forfeit the right to call emergent. Instinct must therefore be **explicit and
minimal**: the short list of things the agent genuinely cannot bootstrap without, each one
visible and defended, none of it doing work that belongs to the learned model.

This is not fussiness — it is what **licenses the emergence claim at all**. The murmuration
argument in `PROTOCOL.md` makes the point in its strongest form: a flock's global "dance"
is *demonstrably* emergent only because each bird's rules are explicit, minimal, and **none
of them mentions the global shape**. Bury or mix the rules and a skeptic can fairly say the
pattern was programmed in unnoticed. The same logic binds here: an explicit, minimal
instinct layer is the precondition for honestly reading anything downstream as emergent.

### Gate 2 — locality by construction (binding design law)

> **An instinct rule may depend only on the agent's own state and its immediate
> perceptual neighborhood — never on global world state, a god's-eye view, or aggregate
> information no embodied agent could have.**

Every rule that enters `instinct.py` **must be expressible using only locally-available
information**: what the agent *is* (its own pose, its own internal state) and what it
*senses* (its first-person perceptual neighborhood — in v0.1, the distance horizon).
Anything that reaches for the world's true layout, another agent's hidden state, a global
count, or any quantity the agent could not itself sense is **forbidden as an instinct
input**, no matter how convenient.

**This holds even in v0.1, where it is not yet observable.** With a single agent, locality
buys nothing you can see: a lone agent following local rules behaves *identically* to one
following global rules, because there is no collective for the difference to show up in. So
the constraint **costs nothing now** — and that is exactly why it must be imposed now. It
is cheap to hold from the first line of `instinct.py` and very expensive to retrofit once
rules exist that quietly assume a god's-eye view.

**Rationale — locality is the precondition of collective emergence.** Murmuration-type
behavior (the future multi-agent milestones — **v0.3** world dynamics, **v0.4** second
agent, per the roadmap) can only emerge if each agent acts on local information. If a single
instinct rule silently depends on global state, it **closes the door on collective
emergence without anyone noticing** — the door does not slam; it is quietly never built.
For the full conceptual case — Reynolds' boids, the empirical ~6–7-neighbor finding in real
starling flocks, and why the interaction (not any bird) holds the dance — see `PROTOCOL.md`,
the two-kinds-of-emergence entry. This document holds the **operational rule**; that entry
holds the **reason**.

### Applying the test

Both gates are checkable by inspection. Gate 1 asks *whether the rule should be instinct at
all*; Gate 2 asks *whether, granted it is instinct, it is stated in terms an embodied agent
could actually act on*. A rule enters `instinct.py` only when the answer to Gate 1 is a
defended "yes, this genuinely cannot be learned first" **and** the rule is written using
locally-available information alone. When in doubt on either gate, the default is **out** —
leave it to the learned model, or restate it locally, rather than admit global structure by
the back door.

---

## 2026-07-07 — Strengthening Gate 2: the derived-variable loophole (closed)

`instinct.py` now exists (created under this law). Building it surfaced a loophole in
Gate 2 as originally stated: forbidding *explicit* global state is necessary but not
sufficient. A rule can honor the letter of Gate 2 while breaking its spirit by consuming a
**derived** variable that was itself computed from global information. This entry closes
that gap. **It is part of Gate 2, not a new gate.**

> **Locality means not only the absence of explicit global coordinates, but the absence of
> any derived variable computed from information unavailable to the agent's first-person
> perceptual channel.**

The test is not "does the rule name a global coordinate?" but "could the agent have
*produced this number* from what it can sense and what it is?" If the number could only be
computed by someone with a god's-eye view, it is global no matter how many transformations
launder it into a local-looking scalar.

**Concrete leaks to watch — each is forbidden as an instinct input:**

- **Global normalization.** Dividing or scaling a local reading by any scene-wide quantity:
  object **density**, **map size** / world dimensions, scene-wide **scale** or extent. "I
  only normalized it" means the world's size (or count, or extent) was consumed — the leak
  is in the divisor. A local reading may be scaled only by a constant the agent is born with
  or by another local reading, never by a property of the whole scene.
- **Debug / visualization variables.** Anything that exists only for the researcher's
  god-view: **god-view coordinates**, **bounding boxes**, **object IDs / `kind` labels**,
  **distance-to-global-center**, absolute world position. These are legitimate for the
  top-down debug renderer (`world.py` `render_debug`) and for the replay's god-view — and
  **never** legitimate as an instinct input. `REPLAY_SCHEMA.md` already warns that object
  `kind` is a god-view label the agent never perceives; the same line holds here.

**Gate A — the executable form of locality (machine-checkable).** The instinct/policy path
must be runnable given **only** the first-person percept plus the agent's own allowed
internal state. `instinct.py` enforces this *structurally*: `random_walk_action(rng)` takes
only the agent's own randomness and imports neither `world` nor `perception`, so it
**cannot** read any of the leaks above — the absence of the import is the guarantee. The
no-leakage test asserts it. If a future rule cannot be written to pass Gate A, it fails
Gate 2 and belongs in the learned model, not `instinct.py`.

---

## 2026-07-07 — Shared encoder and locality (common inheritance, not global state)

**A frozen encoder shared across agents does *not* break locality.** It is **common
inheritance** — a shared species-level perceptual apparatus (the phylogeny/ontogeny framing
in `FRAMING.md`: the frozen encoder is the inherited "seed"). Each agent still reads only
its *own* first-person input through that encoder; sharing the *apparatus* gives no agent
access to another agent's state or to the world's true layout. Two animals of the same
species share a visual system without either seeing through the other's eyes. Gate 2 holds.

**But convergence produced by the shared encoder must be declared for what it is.** If two
agents come to behave or represent alike *because* they share the encoder, that is
**alignment by shared predisposition**, **not emergent social consensus**. They did not
*reach* agreement through interaction; they **started aligned** by common inheritance.

> **Standing trap for the multi-agent / lexical-consensus line (v0.4+):** do **not** mistake
> shared-inheritance convergence for emergent agreement. Before any "the agents converged"
> claim, the shared-encoder null must be ruled out — agreement that a shared predisposition
> fully explains is not consensus. See `FRAMING.md` (2026-07-07 cross-link).

---

## 2026-07-07 — Deferred law (written now; operative when the substrate exists)

**This section is DEFERRED LAW.** The disciplines below only *bite* once there is something
to observe — a learned predictor and/or multiple interacting agents (**v0.3+**). The
machinery is **deliberately not built now**, and nothing in v0.1 implements it. They are
**written now on purpose**, for the same reason the rest of this document is: a discipline
settled in advance cannot be **retrofit-rationalized** after results are in. When the
substrate exists, these become operative exactly as written — the analogue, for *behavior*,
of the pre-registration's commit-in-advance decision table.

### Deferred discipline 1 — the Emergence Ledger (Gate C)

Once there is behavior to observe, **every observed behavior must be classified into exactly
one** of these five origins, in a mandatory table accompanying any result:

| Origin | What it means |
|---|---|
| Hard-coded world physics | Enforced by the environment (`world.py`): collision, impenetrability, geometry. |
| Hard-coded instinct | A preinstalled rule declared in `instinct.py` / `INSTINCT_MANIFEST`. |
| Learned predictor | Structure the forward model acquired from its own prediction error. |
| Inter-agent interaction | A consequence of agents acting on one another (multi-agent only). |
| Artifact / debug / visualization | An effect of the renderer, logging, god-view, or measurement — not of the agent. |

> **If a behavior cannot be classified into exactly one origin, it cannot be claimed.**

The point is the same as the murmuration argument (`PROTOCOL.md`): a behavior is only
honestly "emergent" (learned or collective) once the hard-coded and artifact origins are
positively excluded. The instinct manifest and its hash exist precisely to make the second
row auditable.

### Deferred discipline 2 — Instinct-family registration (the swappable-instinct platform)

When instincts are compared (swap one preinstalled rule for another and observe the
difference), **each family is registered *before* comparison**, and named by its **minimal
local rule — never by an animal species**. Each registration specifies:

- **Rule** — the local information it consumes and the action bias it applies.
- **Excluded information** — what it is forbidden to use (the Gate 2 / derived-variable list).
- **Primary qualitative prediction** — how it should differ from the **random-walk baseline**.
- **Primary metric** — the one number the comparison turns on.
- **Pre-declared parameter range** — small and fixed in advance. *Post-hoc tuning creates a
  new family;* it does not get to reuse the old family's registration.
- **Falsification criterion** — what observation would count against the family's prediction.

**Animal analogies are allowed only *after* the abstract rule is evaluated, as external
interpretation — never as a design spec.** You may say "this local rule turned out to
resemble X's foraging" once the rule has been defined and tested on its own terms; you may
not design "an ant instinct." This is the *Odysseus-tied-to-the-mast* discipline
(`PREREGISTRATION.md`) applied to the instinct platform.

### Deferred discipline 3 — Gates B and C as standing rules

- **Gate B — no zoological naming before results.** No instinct family, rule, or behavior is
  named for an animal or species before its abstract local rule has been evaluated. Zoology
  enters only as post-hoc external interpretation (discipline 2).
- **Gate C — the ledger.** No behavior is claimed as learned or emergent until it is entered
  in the Emergence Ledger (discipline 1) and its origin positively established.

*(Gate A — the executable no-leakage form of locality — is operative **now**; see the Gate 2
strengthening above. Gates B and C are deferred law, operative from v0.3+.)*
