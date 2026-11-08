# EXP-007B — Does seeing the other larva change the next turn?

## Execution closure — Part B of EXP-007

All 16 fixed case assignments, 32 base worlds and 64 lives completed locally on
Windows, directly on main. Horizon 1,024. Two local CPU workers collected 32 new
worlds with zero reused worlds in 298.218 seconds. Every world
passed full mechanics and encounter reconstruction before collection completion;
the parent complete-cohort pass also validated all 32 before analysis/rendering.
There was no remote simulation, evaluation extension or additional full-life variant.

Freeze commit: `971c4f3a5ce74a114bf3fe7fcc07e9b578283fea`.

Independent seal commit: `4f67b04f413ad2461c1ca8fb05dd56f06b91d76e`.

Input identity: `ad7426668ff90e48deff7733ae1bb03e403c1f52b2d85b64720e6c2ad6c40ea3`.

All 128 frozen source/input hashes, actual stream assignments and inherited
EXP-007 identity remain verified. The protocol, source, config, original case
assignments, analysis and engineering evidence were committed before collecting
or inspecting any Part B evaluation outcome. The seal was verified against
committed bytes and pushed before collection. No historical experiment was
prepared, resealed, rerun as a cohort or modified.

The final applicable regression suite passed 184 tests, including 12 new Part B
checks and 11 original EXP-007 tests. Two inherited Pillow deprecation warnings
remain. The disjoint smoke passed four instrumented worlds, four instrumentation-
off comparisons and four inherited-adapter comparisons, all horizon 128. See the
frozen ENGINEERING.md, engineering_checks.json and full_checks.xml. The stream
audit intentionally reuses 83 original evaluation component assignments, with
13 new engineering and one new analysis component disjoint from all old streams.
Counterfactuals use exact independent clones of the base private and allocation
RNG states. No branch seed or independently evolving hidden life is introduced.

The raw collection contains 32 atomic complete gzip records totaling 76,315,629
bytes. It includes all 768 qualifying onsets, full pre-decision snapshots and
2,296 discarded one-step branches (four per L onset, two per D onset). Hash and
assignment validation precedes reuse; full validation checks original prey paths,
new capture/reappearance schedules, uniform awards and draw/no-draw rules, exact
individual energy ledgers, private memories, original recovery, death removal,
empty static scenes/costs, all onset criteria and reconstructed one-step branches.
Visible clones reproduce complete actual transitions and state/RNG signatures;
peer proposals stay fixed. The independent steering arithmetic receipt recounts
raw issued angles using atan2(sin(delta), cos(delta)) and matches all frozen case
and arm totals. Independent per-life endpoint energy identities balance exactly.

The actual 20,000 by 16 bootstrap indices match the prospective deterministic
receipt, canonical digest
`25df9d5b64cc92dcc4b846a15859bc79a4733cafaa98bc7adf3162e9b7139cec`.
The generator, seed, mapping strata and estimator were committed before outcomes;
no draw or analysis choice was selected after collection.

The preservation audit rechecked all 237 retained original EXP-007 files against
the pre-run baseline, including 160 original compressed records (242,068,633
bytes), its source/reports and original local playback. All bytes are unchanged.
New outputs stay in the sibling Part B directory. Unrelated v0.3 edits stay
outside the scoped commits. historical_preservation_check.json refers to the
immutable baseline historical_integrity.json.

## Results and review

[RESULTS.md](RESULTS.md) is the frozen generated report; [FINDINGS.md](FINDINGS.md)
interprets it. CASE_COUNTS.csv has 32 rows, ROLE_COUNTS.csv 64, ENCOUNTERS.csv 768
and INDIVIDUALS.csv 64. All cases and roles, including any missing exposure, remain
represented. [CASE_008_REVIEW.md](CASE_008_REVIEW.md) labels post-hoc review notes
and includes every onset in the prospectively fixed illustration case.

Playback defaults to case 008, common snapshot, visible versus focal-hidden
one-step, with both larvae in both panels and trails off. The first role-1 onset
has unchanged steering; role 2 at step 1 provides an immediate contrast without
food masking or current retrieval. All cases, roles, onsets, both arms and L
zero-value views are available. Full-life L/D playback is separately labeled.
No encounter branch advances beyond one step. The canvas/data/control harness
passed 2,360 states and an explicit empty-encounter fixture. Eighty drawing-
command frames were generated, with six final representative frames inspected.
This does not claim native-browser layout, accessibility or trusted-input QA.

Report: `C:\seed-world-model\v0_4\experiments\exp_007b_peer_visibility\RESULTS.md`

Playback: `C:\seed-world-model\v0_4\experiments\exp_007b_peer_visibility\results\ad7426668ff90e48deff7733ae1bb03e403c1f52b2d85b64720e6c2ad6c40ea3\playback.html`

Raw checkpoints: `C:\seed-world-model\v0_4\experiments\exp_007b_peer_visibility\results\ad7426668ff90e48deff7733ae1bb03e403c1f52b2d85b64720e6c2ad6c40ea3\checkpoints`

```powershell
Set-Location 'C:\seed-world-model'
python -m v0_4.experiments.exp_007b_peer_visibility.run --evaluate --workers 2 --validate --analyze --render
Start-Process 'C:\seed-world-model\v0_4\experiments\exp_007b_peer_visibility\results\ad7426668ff90e48deff7733ae1bb03e403c1f52b2d85b64720e6c2ad6c40ea3\playback.html'
```

The resume command validates and reuses compatible completed records; missing
worlds restart from their fixed assignments. Never prepare or reseal completed
EXP-007 or EXP-007B. Large raw records and playback stay local; raw and artifact
hashes, summary tables and provenance are committed. completion_checks.json and
artifact_manifest.json record the final checks and local output bytes. The
results commit is the commit containing this closure; its exact SHA is returned
after the normal push to origin/main.
