# V05-OBS-001 · When two larvae remember different places

This post hoc analysis follows an observation by Patricio Vera during the EXP-003 replay. It reads the [original study](../../experiments/exp_003_yolk/RESULTS.md) at [af779bb](https://github.com/patriciomvera/seed-world-model/tree/af779bb1ff847db45e5b6dd14dcc67a6ea8c73df) without changing its records. The full set of reciprocal continuations extends the earlier one-step checks. E14 was already examined and is included once per direction.

## Reproduce

Use the root of the v0.5 pilot checkout. The recorded environment was Linux, Python 3.12.16, NumPy 2.3.5 and SciPy 1.17.0. The verification command uses a temporary folder. It checks the earlier package and compares the rebuilt files against this archive. Keep Python assertions enabled.

```sh
python -B -m v0_5.analyses.exp_003_memory.audit
```

To retain a new copy, supply a fresh output folder. The optional figure command also requires Matplotlib.

```sh
python -B -m v0_5.analyses.exp_003_memory.audit --out memory-repeat
python -B -m v0_5.analyses.exp_003_memory.figure E14.png
```

Different math libraries can affect long floating-point trajectories. Inspect any mismatch before interpreting it. The reference test compares decompressed JSON bytes so the gzip header does not affect the check.

## How to inspect the evidence

1. [All 128 pairs](evidence/pairs.csv) compare Y and U within each combination of case and food delay. A delay of 1024 means no prey. The identity flag requires the same number of steps, poses including heading, issued commands and captured prey IDs at every step. It allows different internal states. An empty difference field means no difference in the recorded sequence. If one sequence ends earlier, the first missing step counts as a difference.
2. Select the first differing issued command only when both actions use the return mechanism. Both runs are reconstructed from birth and checked against their entire frozen traces. Before the command, the two worlds must match in pose history, physical scene, visual depths and colors, orientation and private and allocation RNG states. Each comparison must show a shared capture that refreshed U's place and left Y's earlier place intact. The other two command divergences remain in the census.
3. [All 22 interventions](evidence/interventions.csv) contain two recipients per eligible pair. Before sensing at the selected step, copy just the other run's two location coordinates in the shared internal reference frame. Retain the recipient's timestamp, stored gain, cue associations, energy, yolk, private RNG state and world. Advance through the original controller and simulator. Check the factual prefix and the first resulting command and pose. Forward motion, later random draws and survival are free to vary.
4. [Modified trajectories](evidence/continuations.json.gz) hold 22 complete lives with the step and donor. The unmodified comparators are in [the original traces](../../experiments/exp_003_yolk/results/traces). The [summary](evidence/summary.json) includes the uncompressed payload hash and the independent inspection of E00 at step 60. [The original E14 follow-up](../../experiments/exp_003_yolk/results/followup.json) also tested copying the entire location record. Only its two coordinate interventions enter this analysis.

This is an audit of a particular mechanism. The split is selected using observed actions. The same case appears at multiple delays and the two directions share a history. Neither the 22 copies nor the 128 pairs are independent draws from a population.
