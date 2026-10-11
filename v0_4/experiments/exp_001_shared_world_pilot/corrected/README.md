# Corrected EXP-001 execution and provenance

Date: 2026-10-11. This is an eight-bundle exploratory feasibility pilot, separate
from the original simplified pilot. Read the canonical D3 design and dated deviation
record in `docs/v0_4/README.md` before interpreting either cohort.

Collection is complete. See [results and limitations](RESULTS.md) for the sealed
snapshot, all individual outcomes, joint-alive coverage, feeding/energy accounting
and exact reproduction commands. The engineering evidence is in [ENGINEERING.md](ENGINEERING.md).

## Inherited components

`v0_4/reference/*.py` ports all 23 historical Python modules from EXP-005 executable
`e090753800d40ac90189357daa967de6edc546fe`. Only absolute import namespace changes
(`seed_model` → `v0_4.reference`) are applied. The source verification test compares
each file with its Git object after that exact transformation. Relative imports remain
within the historical port. The current dirty v0.3 package is never imported.

The active controller reuses historical ROM, associative controller, candidate-local
key/trace/retention, recovery, orientation, spatial anchor and return state. Arbitration
and consequence updates in `seed_model/controller.py` are extracted from historical
`moving_prey.transition`. Exact single-disc parity checks compare four seeded lives
for up to 256 transitions, including action, RNG, pose, energy, acquired state and
working state. Historical regression checks exercise capture, geometry and lifecycle.

The simulator stores physical poses separately from `ControllerState`. Decisions
receive only that own state, ordered binocular rays, inherited controller and private
RNG. Consequence updates receive body-frame motion and own energy consequences.
An acquired anchor is the integrated organism displacement at positive energy gain,
not the true prey location. Observer IDs, poses and records never enter decisions.

## Explicit embodiment adaptations

Legacy diameter D=1 maps to L=1; one historical length unit equals one body length.
World distances, ray maximum 20, motor commands .2–.6, orbit .75, prey speed .05,
metabolism 1/256, initial reserve .75, yield .25 and eight-step replenishment retain
historical units and rules. Capture remains the inherited radius-.1 frontal disc at
.5L, using 32 synchronous mouth/prey samples after the physical turn.

The body is a convex polygon with rear tip −.5L, rounded front cap centered .32L,
longitudinal cap radius .18L and lateral radius width/2 (.18L). Twelve cap segments
include the eye anchor vertices at ±30°: forward .4758846L, lateral ±.09L. Eye axes
remain ±30°, FOV 120°, and the two ordered 77-bin channels are distinct. Vision,
contact, validity checks and rendering all use the exact same body vertices.

Prey is an ellipse of length .05L and width .03L, represented by twelve edges;
orientation follows its orbit angle. Capture retains the abstract synchronous mouth
rule with prey's half-length radius .025L. That is an explicit circular capture envelope,
not a reinterpretation of length as radius, and it does not change yield/resources.

Historical central-ray sampling can miss small prey, and the inherited ROM discards
patches narrower than 3°. The common sensory adaptation casts nine subrays within
each angular bin, keeps the minimum first-surface depth, then applies an adjacent-bin
minimum of radius one within each eye. All surfaces, including walls/companions, use
the same support. Ordinary occlusion occurs before pooling. This angular support
broadens measured silhouettes, is installed sensory machinery, and is not food
recognition. It neither uses labels nor invents hits from simulator target data.
Focused tests require real controller approach candidates at distances .65, 1.2, 2.5
and 4L at bearings −20°, 0°, +20°. Unexamined bearings, near-eye blind zones and
remaining finite angular sampling limits remain limitations.

## Shared transitions and pairing

Activate due prey at time t. Both organisms observe/decide from that state. Resolve
their polygon rotation in 32 synchronous increments, then translation in 32 increments.
When a conservative enclosing-circle clearance proves the full turn and translation
are contact-free, the equivalent direct kinematics are used. Otherwise an increment
that intersects static geometry is rolled back for that organism; mutual
intersection rolls both back, with a recheck against static rollbacks. This conservative
polygon contact rule replaces historical disc sliding for the adapted body; it can
impede movement and is explicitly a simulator adaptation, common to A/B/C.

Evaluate inherited swept mouth/prey capture using resolved post-turn and post-translation
poses. Exclusive claims draw no allocation randomness. Contested claims draw one
uniform eligible index from a dedicated allocation RNG. Consume each item once and
schedule reappearance at t+delay+1 (eight fully unavailable transitions). Apply cost,
food energy and reserve cap; integrate body feedback; update recovery, association and
anchor; mark exhaustion. Terminal bodies disappear from contact and visual scenes;
terminal controller state/RNG is frozen and reserve is zero. Survivors continue.

Two starts use historical near-left ranges and their right-side mirror; orientation
points initially inward. Sample each pose independently, then randomly assign the
two slots to roles. Independently sample reflection, prey phases and controller seeds.
Reject invalid/overlapping configured poses. A1/A2 inherit each paired role's exact
pose, seed and empty state. Every condition uses the same initial prey and settings.
B excludes companion geometry from rays and occlusion; C includes its body as an
ordinary polygon. Physical rules remain common. Realized prey availability can diverge
after different capture histories without changing the supply rules.

## Snapshot, execution and outputs

The fresh pilot domain is `v04/exp001/corrected/pilot`, root seed 202610110401.
Engineering uses `v04/exp001/corrected/engineering` and fixed named fixture seeds.
Future evaluation domain `v04/future_evaluation/reserved` is reserved and never run.
Eight independently seeded bundles produce A1/A2/B/C (32 worlds, 48 lives), horizon
1,024. Representatives are minimum, upper median-ranked, maximum case-level C−B
pair reserve, ties broken by case ID, fixed before pilot execution.

Preparation fixes configuration, manifest and all runtime-source hashes. After the
snapshot commit, sealing verifies every input against that exact committed tree and
records its SHA. Runtime rejects source/configuration/manifest mismatch. Atomic gzip
checkpoints include identity, executable SHA, full records, completion and integrity;
temporary writes are ignored. Compatible completed worlds are reused. Collection
rejects missing, corrupt, incompatible, truncated or wrong-cell records before analysis.

From repository root:

```powershell
python v0_4/experiments/exp_001_shared_world_pilot/corrected/run.py --prepare
python -m pytest v0_4/tests -q
# Commit the execution snapshot, then seal once at that snapshot commit.
python v0_4/experiments/exp_001_shared_world_pilot/corrected/run.py --seal
python v0_4/experiments/exp_001_shared_world_pilot/corrected/run.py --pilot
python v0_4/experiments/exp_001_shared_world_pilot/corrected/run.py --analyze --render
```

For ordinary reproduction/reuse after the completed handoff, keep the committed
execution_record.json and run only `--pilot --analyze --render`; do not reseal at a
later documentation commit. `--max-worlds N` bounds new world writes and allows
interrupt/resume checks without changing seeds. Analysis/rendering never launch lives.
Results are under `corrected/results/<input_identity>/`: 32 atomic world checkpoints,
analysis, report, all-case SVG atlas, synchronized HTML playback and detailed views.

Interpretation remains exploratory. Resource changes and formal sample-size decisions
must follow the observed feeding/energy histories; this correction does not run a
formal evaluation, resource sweep or parameter search.
