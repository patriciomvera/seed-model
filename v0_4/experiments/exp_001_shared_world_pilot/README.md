# EXP-001 shared-world feasibility pilot

This version-owned pilot adapts the historical EXP-005 `recovery_local_spatial`
organism from executable commit `e090753800d40ac90189357daa967de6edc546fe`.
It retains local survival/recovery, ideal self-orientation, bounded candidate-local
association, and a replaceable food-place anchor with installed return/search.
It excludes visual guidance, relative-action selection, social rewards, communication,
shared memory, alignment, and neural encoder/predictor work.

Run `python v0_4/experiments/exp_001_shared_world_pilot/run.py --prepare`, commit the
resulting execution snapshot, then run `python v0_4/experiments/exp_001_shared_world_pilot/run.py --pilot --analyze`.

## Morphology and adaptation

Organism length is `L=1`, width is `0.36L`, and the body is a rounded front with a
tapering rear represented for contact/occlusion by a conservative `0.5L` envelope.
Prey length is `0.05L` (not a radius), width is `0.03L`, and raycasting uses its
`sqrt(length²+width²)/2` enclosing radius. Eyes are at `(0.42L, ±0.11L)` and the
mouth is at `0.50L` with radius `0.07L`. The legacy disc diameter was `1.0` world
unit, so all historical distances, movement, sensing and mouth offsets map one-to-one
to body-length units; only prey changes from legacy radius `0.05L` to length `0.05L`.
The 24 five-degree frontal rays can hit the prey enclosing geometry at useful frontal
bearings. Misses between ray centers are angular sampling limits, not preprocessing or
privileged food access.

## Synchronous semantics

Both organisms sense and choose from the same pre-transition state. Actions then move,
contact is resolved symmetrically, moving prey capture is evaluated, a contested prey
is allocated by a dedicated RNG, energy/memory update, then terminal status is set.
An unavailable prey cannot be consumed twice and reappears after eight transitions.
Terminal bodies are removed from contact and visual scenes; their reserve contributes
zero thereafter. B and C share every rule except B removes companion geometry entirely
from raycasting, while retaining physical contact.
