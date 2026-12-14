# EXP-005 · Original Git objects

The local evaluation used the design at `bbd2f84` and the results at `e202134`. The publication service wrote new commit metadata for GitHub. Both published file trees match the corresponding local trees byte for byte. The following two files preserve the original Git commit payloads recovered from `Seed-EXP005.bundle`. Each includes its final line feed.

| Stage | Original commit | Published commit | Identical Git tree |
| --- | --- | --- | --- |
| [Design and seeds](protocol.commit) | `bbd2f8408658108e02cccef206683112b2a062bb` | [d2a214f](https://github.com/patriciomvera/seed-model/commit/d2a214ff58310ddb7b7084df4f11a43a1c873538) | `50a2f38c3fb0a3e8056c55311f9517ea3c3b4839` |
| [Results and analysis](results.commit) | `e202134bed69a09159ad6708953d4016ec4d07e0` | [9876802](https://github.com/patriciomvera/seed-model/commit/9876802812b0f07f03c42b4f47c63d99931c653e) | `9d74abb87586254869d8d2374479683f2d38b5a6` |

The original protocol parent is `c34934679746b61d012411c4f9512a281ac3a8ed`. The original results commit names the original protocol as parent. Later publication work updates the replay, line endings and documentation in separate commits.

## Verification

From this directory in a full checkout, these commands print the two original commit IDs followed by the two published tree IDs. They leave the checkout unchanged.

```sh
git hash-object -t commit protocol.commit
git hash-object -t commit results.commit
git rev-parse "d2a214ff58310ddb7b7084df4f11a43a1c873538^{tree}"
git rev-parse "9876802812b0f07f03c42b4f47c63d99931c653e^{tree}"
```

The source archive `Seed-EXP005-Evidence.zip` has SHA-256 `e94023dd4ee12e1f6a5e8f0668f1c7aaca7fcee23127dd40c4cf93df7469dbc5`. Its bundled Git file has SHA-256 `15d0978cb377cd88a22d42590c5ef2a5080a67c77e37c24016e6af7f4ab61367`. All 466 manifest entries were checked at publication. The local freeze establishes the recorded order of work. There was no external preregistration.
