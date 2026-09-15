# Pre-run freeze record

The executable EXP-003 definition was committed as
`82120648a4fb0bbc6f324582b7e2ab9ce40d0751`. This metadata record is deliberately
separate: it does not alter the frozen executable inputs.

| Input | SHA-256 |
|---|---|
| `PROTOCOL.md` | `bd838078946a6c86a6001d6285aacd45905a2b660b70c9f07e9f257403741df2` |
| `config.json` | `6640ee9024b4d425e5656d144bc76b2ce5e8470b33290bfb3f252332bdcd9ac2` |
| `evaluation_manifest.json` | `c71379f8dcae3150a594bc7b6aaf7858be8d20b81b972d544df56daef6076393` |
| `smoke_manifest.json` | `97d838e12c5bb29443fb76defd8725edc492af24000bfef1179ebfb8ae87227a` |
| `run.py` | `ed8c253b12a45387eeb73bcf9607a7ee1c6bb2c8bc79c8cf72137b10f9d6b5a2` |
| `analyze.py` | `c60463118b422059ea693b5e5f636ce556fd94ee51580cb42370543025efefcb` |

The two 32-transition smoke cases, their controller/initial seeds, and all 64
evaluation cases are frozen in their separate manifests. No 512-transition
evaluation life has been run under this definition.
