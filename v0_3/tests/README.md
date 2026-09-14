# v0.3 engineering checks

The executable tests in this directory verify inheritance and package boundaries only. They
compare representative geometry, rays, collision, and local-ROM decisions with v0.2; verify
energy, contact, feeding continuity, lifetime reset behavior, full-strip preservation, RNG
reproducibility, and independent package imports.

They do not test survival, learning, memory utility, V03-H1 through V03-H4, real encoder
latents, or scientific outcomes. Real encoder validation remains a documented pending check.
