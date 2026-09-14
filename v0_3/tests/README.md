# v0.3 engineering checks

The executable tests in this directory verify inheritance and package boundaries only. They
compare representative geometry, rays, collision, and local-ROM decisions with v0.2. ROM cases
cover explore, approach, avoid, persist, persistence expiry, and approach-to-persist transition,
including actions, modes, working state, and post-decision RNG state. They also verify energy,
contact, feeding continuity with non-empty working state, non-mutating lifetime reset behavior,
historical full-strip pixel preprocessing, RNG reproducibility, pose-independent local decisions,
and independent package imports.

They do not test survival, learning, memory utility, V03-H1 through V03-H4, real encoder
latents, or scientific outcomes. The pose check verifies the present wrapper behavior; it is not
a general proof against every future information leak. Real encoder validation remains pending.

Static-foraging checks additionally cover visible, occluded, depleted, and deterministically
reappearing food; movement, collision, contact, one-time consumption, next observation, additive
energy accounting, near-exhaustion ordering, terminal behavior, controller boundaries, and
reproducibility. They are engineering fixtures, not learning or survival outcomes.
