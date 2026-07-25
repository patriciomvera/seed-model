"""Seed World Model v0.2 — binocular body and perceptual contract.

Stage A (this package, current state): pure geometric validation of the inherited
binocular morphology fixed by ``docs/V0_2_BINOCULAR_CONTRACT.md``. No learning, no
predictor, no encoder inference, no moving objects, no metrics. The package passes or
fails against the contract geometry; its tests (``tests/``, grouped by contract §12)
ARE the Stage A gate.

This package is self-contained and does NOT import from the frozen v0.1
``experiment/seed_world`` tree. It reuses v0.1 *idioms* (helper names ``sha256_of`` /
``canonical_json``, the ``{content, manifest_sha256, provenance}`` manifest shape, the
``param_sha256`` procedure) so artifacts stay legible across versions — but the code is
independent so each version is reconstructable on its own.

Authoritative-source discipline: ``morphology.MorphologyConfig`` is the single source of
truth and the single deterministic derivation path for the body/sensor geometry. No other
module re-derives morphology from its own constants (contract §11).
"""

__version__ = "0.2.0"
