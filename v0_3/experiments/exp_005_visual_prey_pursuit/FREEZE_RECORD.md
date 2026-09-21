# EXP-005 executable freeze record

**Freeze date:** 2026-09-21

**Executable commit:** `e090753800d40ac90189357daa967de6edc546fe`
**This record's role:** documentation only. It is intentionally excluded from the runner input identity, so recording the freeze does not invalidate compatible execution checkpoints.

## Frozen evaluation inputs

| Item | SHA-256 |
| --- | --- |
| Configuration | `6d99dd8ed1f692ef51a916058eb7886423e9725c95a0faa39154010ba8aac3a7` |
| Evaluation manifest | `e116e90696e79d2b964cc32fd339508746c10e6c226bf50f062be2f8cb550b00` |
| Smoke manifest | `57746d63bbff1f195b601b60430e2fd0724a4876c74d3e5d4106f2b3408ab240` |
| Runner source | `bbf5182dd58ea6188d88fa84b56e89d40da62e48f8f0270930f3dee718dbbca0` |
| Analysis source / analysis identity | `8214d6d7eeb56cbda65374648393b5342fd12c079a235943c2a489301d744f17` |
| Evaluation input identity | `ab45e4e42ac0d4a92d9cf42a7848def14025c632ee0e80bd4416acc6d230116f` |
| Smoke input identity | `275f438852e05ec533af75c44f28c7f47c3fbe31d9735d8b0fea7280d4bb89ff` |

The runner computes an input identity from the canonical configuration hash, the selected manifest hash, and hashes of `config.json`, both manifests, `run.py`, and `analyze.py`. `PROTOCOL.md`, this freeze record, and later result documentation are deliberately not identity inputs. Any change to an included executable input produces a new checkpoint namespace and cannot be represented as this frozen executable.

The complete corrected smoke evidence is [`results/smoke_attempts/275f438852e05ec533af75c44f28c7f47c3fbe31d9735d8b0fea7280d4bb89ff/smoke.json`](results/smoke_attempts/275f438852e05ec533af75c44f28c7f47c3fbe31d9735d8b0fea7280d4bb89ff/smoke.json). Evaluation remains pending; no evaluation lifetime belongs to this freeze record.
