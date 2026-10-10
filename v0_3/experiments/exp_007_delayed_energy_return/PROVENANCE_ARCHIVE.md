# EXP-007 supplementary archive and provenance limits

Archive audit date: 2026-10-10. This is a preservation record made at v0.3 closure,
not a pre-execution freeze. Existing protocol, configuration, manifests, report,
analysis, payload, and their historical metadata are preserved without alteration.

## Available records

The existing evaluation manifest declares 64 paired cases (32 original and 32
reflected), two conditions, and three arms: 384 lives. The final-identity local
checkpoint filenames match the expected 384 unique cells, without missing or extra
identifiers. Smoke and prior-input attempts are not included in the archived
[evaluation payload](results/evaluation.json.gz) or [analysis](results/analysis.json).
Checkpoint caches remain local and unchanged.

The [reported primary result](REPORT.md) is moving_slow relative_delayed minus
relative_short restricted reserve: -0.049811, descriptive 95% paired-bootstrap
interval [-0.110324, +0.008844], with 18 positive, 17 tied, and 29 negative pairs.
Use the explicit `primary` analysis entry: a duplicate comparison under secondaries
uses a different bootstrap seed and must not replace the primary interval.
The treatment combines changed return semantics, a 64-transition return window,
and retention 256, versus the short mechanism's retention 12. It is not a clean
single-factor comparison or an adaptive-minus-frozen primary comparison.

## What the existing identity verifies

A bounded read-only audit recomputed the recorded input identity using the existing
configuration, evaluation manifest, runner bytes, and 29 seed_model Python source
files. It reproduced the final recorded identity exactly. No scientific modules
were imported, no outcomes reanalysed, and no lives or tests were run.

| Recorded/recomputed item | Value |
|---|---|
| Evaluation input identity | `76a1ee93b924253260739c0973f4cd46683e3b9cf0e33b6b6e20d02874cfe46b` |
| Canonical configuration SHA-256 | `c60b05a23b36bda1a45b40215b483a8441fe507ed5e41396cb2bd1689e41e0d6` |
| Canonical evaluation-manifest SHA-256 | `59a3c85136420a7d82fc40a4d0f3b6170e3659d9f45e380873fc959b953f6f0a` |
| Raw runner SHA-256 | `b377cfe38ecc1ee6fdeed2339c017e2e80d74e12c81829c0212ec9ec8508802e` |
| Aggregate seed_model source digest | `55beba5260a76e0901b7425128c6b033bf4e4b790e54d22fdae2dc1ca6423747` |
| Historical `executable_commit` label | `4d60120a9ad53855fb6aad90d55f1a69b708d485` |
| Recorded environment | Python 3.13.0; NumPy 2.3.3 |

Canonical JSON digests are not raw file hashes. The aggregate source digest follows
the runner's ordered relative-path and byte hashing convention, including its
Windows path spelling. These values establish content compatibility with the
recorded fingerprint, not independent authentication of the exact implementation
loaded during execution.

## Executable provenance limitation

The historical Git label identifies the EXP-006 repository state. That commit
contains neither EXP-007 nor the delayed-return implementation. The collector
records HEAD at collection time; the inspected checkpoint labels also name that
HEAD. No original EXP-007 Git freeze or separate execution-metadata file is
available. Publishing these files now cannot retroactively create one.

[local_seed_model_snapshot.zip](local_seed_model_snapshot.zip) preserves the
available 29 source files byte-for-byte under `seed_model/`, excluding bytecode
and caches. This is a snapshot of source available at the archival audit, not an
invented or reconstructed historical tree. The local production modifications
to moving_prey.py and relative_motion_memory.py are left untouched and unstaged;
the archive does not install a new production behavior. A local untracked test
is also left untouched, outside this archive.

Thus the available source matches the execution identity, but a complete
pre-execution executable snapshot and the exact loaded implementation cannot be
independently established from the available evidence. EXP-007 remains
supplementary, with its unfavorable recorded result retained.

## Raw preserved artifact hashes

| Artifact | SHA-256 of archived bytes |
|---|---|
| REPORT.md | `81a0186167a2b3bbc79be91f3feb541b512d58ed2aa86046c95d8edcfae7d890` |
| PROTOCOL.md | `546d4f75783470b6a4b863312534e7f964bddc6c66ff3c66f36e0585caf5b5d4` |
| results/analysis.json | `81ccdb2cd6030fce602c5ef39894446fb0caf7b200f6c93022a0600e46e00cfa` |
| results/evaluation.json.gz | `81a4a1c961a75f90ca2840a3841ef1d01e50e1a27350585cdfb4a961af8b5b25` |
| local_seed_model_snapshot.zip | `fff4caec175bb7d6a623ab7d32b85ecd0615a1002eca48bbf627338d3dd3df7d` |
| Archived seed_model/moving_prey.py | `422698cedafb3974a03ecdb39e3b3491ec7fdf119cb74172ebd458d32a64f67a` |
| Archived seed_model/relative_motion_memory.py | `4e82f5c3b2ea1106797292f9d9938a4027b6912232b5af25f189640f261738aa` |

No planned figures or separate detailed mechanism summary were found. The archive
does not generate replacements or claim completion of missing presentation
artifacts. These limitations do not block the [v0.3 closure](../../../docs/v0_3/V0_3_CLOSURE.md).
