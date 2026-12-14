# Seed Model v0.5 · EXP-005

[Design fixed before evaluation](PROTOCOL.md) · [Findings and caveats](RESULTS.md) · [Decision records](results/transfers.csv) · [Relay contrasts](results/contrasts.csv)

**Two different interventions.** R repeats the opportunity behind E14 with moving prey and new worlds. L tests whether the effect of a first larva's exposure to obstacles reaches a third through the food records a second larva leaves. The experiments use different arenas, time windows and outcomes.

## Replay

Open Seed-EXP005.html in a recent Chrome, Firefox, Edge or Safari. It reads compressed records inside the file and needs no connection. Choose A, B and C in turn to follow a set. Each button resets the clock to that organism's own life. The primary comparison at C is the branch descending from A with obstacles against the branch descending from A without obstacles. The two transfer arms can pass empty records. “Blank” means that the specified larva starts without any transplanted records and then learns normally.

The E14 tab has a separate screen for the two unmodified profiles. Eligible worlds also have a within-recipient replay. “Transfer” stops just before the decision with the new coordinates in the modified copy. “First split” finds the first difference in full-precision issued commands, which can be later or absent. Display colors are illustrative. The position of prey refers to the capture step, so the prey may remain visible on the frame of capture.

## Reproduce the study

Use the experiment folder in a checkout of Seed Model, or the included minimal source tree in the evidence archive. Run commands at the root containing v0_4 and v0_5. The numerical environment used Linux, Python 3.12.16, NumPy 2.3.5 and SciPy 1.17.0. Keep assertions enabled. New output directories must be absent. A single CPU worker suffices. Paths in these commands work in PowerShell and in a POSIX shell.

```sh
python -m pip install -r requirements-repro.txt
python -B -m v0_5.experiments.exp_005_memory_relay.replicate --out repeat/R
python -B -m v0_5.experiments.exp_005_memory_relay.relay --out repeat/L
python -B -m v0_5.experiments.exp_005_memory_relay.components --raw repeat --out repeat/components
python -B -m v0_5.experiments.exp_005_memory_relay.verify --raw repeat
python -B -m v0_5.experiments.exp_005_memory_relay.replay --raw repeat --out repeat/Seed-EXP005.html
```

The evidence archive includes the full records under records/. To check those without running all lives again, use the following command. The optional replay flag also checks historical E14, four new replication worlds, four relay sets and four replays without the one-step probes.

```sh
python -B -m v0_5.experiments.exp_005_memory_relay.verify --raw records --replay
```

For tables in a new location run both analysis passes in this order.

```sh
python -B -m v0_5.experiments.exp_005_memory_relay.analyze --raw records --out new-tables
python -B -m v0_5.experiments.exp_005_memory_relay.diagnostics --raw records --out new-tables
```

## Reading the records

- R case files contain both original lives, the intervention times, pre-decision checksums and branches named by recipient and step. A single branch can satisfy both selection rules. The flag columns in transfers.csv avoid counting the same run twice. A positive switch is a rescue. A negative switch is a loss. The first common return may follow distinct writes. All rows in screen.csv are retained.
- L case files contain nine lives per set, the incoming and outgoing packets, logs and 256 single-decision probes on CT. AT denotes A in the triangle, AO is A in open water. BT and BO receive those histories. BN learns alone. CT, CO and CN receive B's final records. CZ starts blank. C inherits no behavior through a hidden shared process. Its two matched worlds have the same initial setting and private random stream.
- Zero or negative record timestamps at birth encode the age of a received record. Positive timestamps belong to the receiving organism. An acquired location is overwritten at a positive net energy gain. Cues are updated incrementally, may blend earlier value and expire after 64 steps without refresh. A location may expire by age or after the return budget is spent. The same-state ablation groups records by their last write.
- The separate components directory contains two exploratory hybrid C lives of 64 steps per set. TO receives the place from BT and the cues from BO. OT reverses those sources. Components.csv reports the *first different step* of each contrast. A blank means no difference. The position of a place, its age and presence can vary as a unit in this check. Only R explicitly changes just coordinates.
- All stored raw hashes refer to decompressed JSON. The R, L and hybrid phases share no evaluation runs other than the intended within-set controls. A different numerical library can perturb long floating-point paths. Check discrepancies before comparing outcomes.

## Provenance

The design and seed generator were committed locally as bbd2f8408658108e02cccef206683112b2a062bb before either new cohort was run. The previous implementation is c34934679746b61d012411c4f9512a281ac3a8ed. No external preregistration or biological validation is claimed. Controller and environment sources from earlier experiments remain unchanged. The historical control checks all frames against both archived E14 profiles and both coordinate interventions. Initial implementation checks caught a donor-coordinate assertion before new R cases and the inherited 512-step exposure switch before the first L transition. The new wrapper supports 192, 128 and 256 steps. An exploratory comparison normalized tuple and JSON list representations before comparing commands. These fixes changed no assigned sets, endpoints or treatment rules. The component cross and trajectory separation checks are exploratory.
