# Seed v0.4 local evidence review

**Subsequent author decision — 2026-11-21:** v0.4 is CLOSED as a development stage. The [canonical closure](../V0_4_CLOSURE.md) records the achieved experience-to-action capability, observed autonomous feeding and the specific unmet combined feeding criterion. The review text below is preserved as the pre-decision record.

**2026-11-21 (America/Santiago).** Companion to the [closure candidate](../V0_4_CLOSURE_CANDIDATE.md).

## Review baseline

Original checkout: `C:\seed-world-model`, branch `main`, HEAD `97cff99efb3152f929780e693c0b8d543a1e85d8`, tracking the locally recorded `origin/main`. The assigned workspace was empty. The original checkout had unrelated modified v0.3 movement/memory sources and untracked v0.3 evidence, documentation and an EXP-003 patch at its root. Git reported inaccessible old pytest cache directories.

GitHub `refs/heads/main` resolved to `3e2887f3abbc1bb84e3b98f1903ae8b126e0acf3`, which is the delivery patch base. It is seven documentation commits ahead of the original checkout. The isolated patch checkout retains the EXP-007B closing observations and all November 20 project-evolution and timeline additions, and places the November 21 entry after them. [GitHub comparison](https://github.com/patriciomvera/seed-world-model/compare/97cff99efb3152f929780e693c0b8d543a1e85d8...3e2887f3abbc1bb84e3b98f1903ae8b126e0acf3).

The website PR remained open in draft and unmerged, with head `kai/seed-site-foundation` at `602b9ea2d6777499159b061be1237285fde0b99c` in both GitHub reads. [Website draft PR](https://github.com/patriciomvera/seed-world-model/pull/3).

## Artifact inventory

All canonical reports listed in the candidate, the associated local protocols and engineering records, and the recorded snapshots and seals are present where applicable. [Itemized inventory](artifact-inventory.txt) records report and manifest Git blob IDs, full execution identities, frozen source/input checks, original checkpoint counts and numerical and playback availability.

| Record | Original bytes on this machine | Derived output and QA |
| --- | --- | --- |
| EXP-001 initial | Tracked `pilot_records.zip` contains the original `latest.json` archive member. ZIP CRC and Git blob match. | Tracked analysis and trajectory SVG. Historical simplified implementation. |
| EXP-001 corrected | 32 tracked checkpoints. | Tracked report and summaries, synchronized and representative HTML. Reuse the completed browser and parity checks in the experiment's engineering record. |
| EXP-002 | 176 tracked checkpoints and a separate observer trace archive. | Tracked analysis and playback. Reuse completed Edge QA and whole-case results. |
| EXP-003 | 768 tracked checkpoints. | Tracked analysis, planned contrasts, per-life results, and playback. Reuse completed Edge and engineering QA. October 17 wording about consolidating interpretation refers to already available numerical analysis. |
| EXP-004 | 64 tracked final checkpoints and one separate excluded attempt. | Tracked analysis and views. Reuse completed validation, restart receipt, and Edge QA. The post-hoc pair-blocking extraction remains intact. |
| EXP-005 | 96 tracked checkpoints. | Tracked analysis, playback and memory timelines. Reuse completed validation and Edge QA. |
| EXP-006 | 96/96 local checkpoint SHA-256 matches, 76,176,747 compressed bytes. | All 15 artifact-manifest entries match, including the audited and frozen-mechanical analyses. A direct comparison confirms they differ only in audit/validity fields. The observer-banner playback matches its current manifest. Reversing the documented banner insertion and restoring CRLF in memory matched the tracked historical pre-banner SHA-256. A separate original pre-banner file was not found. |
| EXP-006B | 10/10 local modified checkpoints match compressed-file SHA-256, 4,194,852 bytes. The ten original Part A comparators and ten historical verification replays also match their compressed-file receipts. | 32/32 artifact-manifest entries and playback SHA-256 match. Historical JavaScript/drawing QA covers ten original/pivot pairs. |
| EXP-007 | 160/160 local checkpoint SHA-256 matches, 242,068,633 compressed bytes. | 64/64 artifact-manifest entries and playback SHA-256 match. Result tables and receipts are tracked. |
| EXP-007B | 32/32 local checkpoint SHA-256 matches, 76,315,629 compressed bytes. | 116/116 artifact-manifest entries and playback SHA-256 match. Result tables and receipts are tracked. The later closing observations are available via GitHub. |

A Git blob ID here is SHA-1 of the Git `blob <length>\0` header plus file bytes. It identifies tracked evidence including earlier compressed files. Manifest SHA-256 checks read original file bytes, including compressed checkpoint bytes and playback HTML. Frozen source SHA-256 reads the source file bytes. Canonical record hashing uses SHA-256 of UTF-8 JSON with sorted keys, compact separators and ASCII escaping. The frozen runner checks this digest on decompressed checkpoint payloads. Prospective stream separation is a distinct property assessed by the original audit.

When another reviewer needs the large local-only files, transfer the manifest-verified originals for EXP-006, EXP-006B, EXP-007 and EXP-007B into the project's chosen archive and verify the same hashes on receipt. The bannered file is the audited playback reviewed here. If needed, recover the historical pre-banner view in a separately labeled copy using the verified byte reconstruction. The source manifests do not include the four navigation files updated in this review.

## Standalone validation

The inspected entry points read frozen inputs and complete checkpoints, verify assigned cohort identities and canonical record digests, and run the retained mechanical consistency calculations. They print a count when the entire traversal succeeds. Python 3.13.0, NumPy 2.3.3 and SciPy 1.16.2 match the recorded runtime. `-B` prevents creating bytecode in the experiment trees. Execution commands ran from the original repository.

| Cohort | Command | Expected and observed | Receipt |
| --- | --- | --- | --- |
| EXP-006 | `python -B v0_4/experiments/exp_006_feeding_conditioning/run.py --validate` | 96/96 arm records. Exit 0. | [Command output](validation-006.txt) |
| EXP-007 | `python -B -m v0_4.experiments.exp_007_dyadic_competition.run --validate` | 160/160 worlds. Exit 0. | [Command output](validation-007.txt) |
| EXP-007B | `python -B -m v0_4.experiments.exp_007b_peer_visibility.run --validate` | 32/32 base worlds. Exit 0. | [Command output](validation-007b.txt) |

The EXP-007B receipt contains the command output and exit status. The table records the original invocation. The 32 validated base worlds comprise 16 cases and two arms, with 64 individual lives.

EXP-006's mechanical result leaves the [prospective audit](../../../v0_4/experiments/exp_006_feeding_conditioning/PROVENANCE_AUDIT.md) in force. Its case 000/001 controlled probe overlap, unmet autonomous feeding floors and unestablished non-degradation are separate findings. The existing EXP-003 reserve and object-response results resolved the editorial discrepancy without another run.

## Native browser playback

Installed **Microsoft Edge 158.0.4370.33** ran in headless mode at 1440 × 1050 with a dedicated profile and direct local `file:` navigation. Native Chromium canvas, DOM, keyboard/range input and mouse clicks were exercised through the browser's developer protocol. Canvas panels were visibly rendered and checked for layout, displayed content and nonempty pixels. Play advanced transitions and pause held them. Forward/back, case selection and the applicable mode, arm and encounter controls worked in the sampled states. Console error and uncaught-exception counts were zero. [Browser log](browser-review.txt).

| Playback | Cases, controls and comparison with retained records |
| --- | --- |
| EXP-006 · `6f38f22f4dc99fda868ddd19f8c8797e609cbe680a30299efbe3f1dc8878119a` | Registered 000 (green), 026 and 020 (red). R/L/D aligned on one transition scrubber. Terminal energy, cumulative captures and exhaustion labels for all nine lives matched the original checkpoint traces. Play/pause, keyboard scrub, forward/back and the unfavorable post-probe selection exercised. [020 terminal](exp-006-case-020-terminal.png). |
| EXP-007 · `8a682fb4166153863ae3739cd1cba28e737981d909d005b793707daf2864d86c` | Fixed 000 (green), 007 (red), 015 (green). Compared L/L and D/D, role labels and C/P/B/S1/S2 controls at t=1,024. All five modes in 000 and C in the other cases were checked against checkpoints for energy, capture totals and exhaustion. Rescrubbed 015 C to t=102 and checked both panels against the corresponding trace prefix. [000 terminal](exp-007-case-000-terminal.png). |
| EXP-007B · `d1ad84c24032659ae6e1ec4a6e1d438ddc09357a7d7717893b21164baa5d27b0` | Fixed 008 (green) L role 1 step 1 has unchanged steering. Selected 008 L role 2 step 1 starts from the common snapshot and shows issued and actual 0° visible versus −10° hidden, no new prey bins, and no change from zeroing the retrieved value. Checked the effect against its original checkpoint and encounter CSV. D and the red mapping were checked in case 001, including the one-step phase scrub and actual L/L and D/D base lives at t=1,024 against both checkpoints. [008 selected encounter](exp-007b-case-008-role-2.png) · [001 terminal](exp-007b-case-001-terminal.png). |

This covers representative desktop-browser layout and trusted input. The sample leaves other viewports, browsers, assistive technologies and uninspected case/time combinations outside coverage. The earlier generated code and drawing-command coverage remains documented in the execution closures. The screenshots show two presentation issues. The transition readout runs into the speed label (for example, “1024Steps/second”) in all three views. EXP-006's banner also retains the historical statement that native-browser QA was unavailable at the time of execution. If a presentation copy is needed, separate the adjacent labels with CSS spacing and add a dated link to this review alongside the historical QA statement. Keep the canonical file and digest as the reviewed identity.

## Scope and residual work

The author can review the retained shared-world phase with the evidence limits in view. The remaining delivery action is to archive the large verified originals for other reviewers. Functional feeding remains unresolved and migration remains blocked under the existing registration. The [candidate's dated dispositions](../V0_4_CLOSURE_CANDIDATE.md#dispositions-on-2026-11-21) keep the functional question, group compatibility and future research separate.
