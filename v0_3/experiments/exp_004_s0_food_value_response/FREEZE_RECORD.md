# EXP-004 execution freeze record

The executable definition was committed before evaluation as `1fdae982640aeb4975a11a1e348859e986f3562f`.

The completed payload identity is `d130613e4c93403c61c46e806f239167ed2ebdd0893a6fb296f48bbef909d143`.
It contains 64 cases, 576 lives, root seed `2026092004`, and analysis seed `202609200401`.

| Input | SHA-256 |
|---|---|
| config.json | 2e67eeddde40ba298c645f4549dae0834c07e4c903d7d4018ec756af1b84a0e9 |
| evaluation manifest | 581e4659989d5982cfda0891747c0b98bede490a482b6b096a1921ac154cb3a6 |
| smoke manifest | 9d7ec7247615934b752316fe2266f4cd58fd467615ff30b3b55809aa55a2235b |
| runner | 238b02706e36591110db5370b354a7460f9130ba593f5e19e4040d49aea08e2b |
| frozen analysis | 39983e88304369203904440ccab74456eb5a625157163eff0461be04079fd597 |

Known limitations: the controller cannot observe source IDs, yields, global positions, or observer traces. Candidate-local association ranks visible candidates only. The spatial arm retains one latest positive-gain anchor and uses installed innate orientation, steering, and local search; it does not compare remembered source values or implement routes/maps.
