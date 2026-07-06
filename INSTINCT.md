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
