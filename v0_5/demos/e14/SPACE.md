---
title: Seed Model
emoji: 🌱
colorFrom: green
colorTo: blue
sdk: static
app_file: index.html
pinned: false
license: mit
short_description: Change one remembered place and compare two simulated lives.
models:
  - MrPatoVera/seed-model-v0.5
datasets:
  - MrPatoVera/seed-model-foraging
tags:
  - artificial-life
  - computational-ethology
  - memory
  - simulation
---

# Seed Model v0.5 · What if one memory changed?

[Open the interactive Space](https://huggingface.co/spaces/MrPatoVera/seed-model) · [One-page technical sheet (PDF)](https://huggingface.co/spaces/MrPatoVera/seed-model/resolve/main/Seed-Model-Technical-Sheet.pdf) · [Download the offline replay](https://huggingface.co/spaces/MrPatoVera/seed-model/resolve/main/index.html?download=true)

**Patricio Vera · 14 December 2026 · MIT License**

How little does an organism need to learn from experience? In Seed Model, a simulated larva can store the place where it last gained usable energy. A single change to that record can alter its next turn.

[Run a full life on CPU](https://huggingface.co/MrPatoVera/seed-model-v0.5) · [Explore the six data tables](https://huggingface.co/datasets/MrPatoVera/seed-model-foraging)

**Publication status** · Manuscript in preparation for arXiv.

Working title · *Seed Model: Emergence and Persistence of Individual Behavioral Differences in a Minimal Artificial Organism*

## Try it

1. Start with **Energy up front**. At step 26 the two copies have the same pose, food, energy and random states. Only the coordinates of the remembered feeding place differ.
2. Press **First turn**. One turns +20° and the other −20°. Press **Next meals** and try to predict which will survive.
3. Choose **End**. The original caught its next prey three steps sooner, then exhausted its reserve at 398. Its copy was alive at 1,024. Select **With yolk** and **End** for the reciprocal transfer. Both survive.
4. Below the replay, move the diamond. The live calculation applies the return rule to a location of your choice at this checkpoint. The arrow shows the requested heading. Its length is illustrative.

## Technical specification

| Component | E14 configuration |
| --- | --- |
| Research question | Can one remembered feeding place change a simulated larva’s next action and eventual survival? |
| System | One fixed-body, autonomous larva in a 12 × 10 arena with two moving prey. Food is available from birth. |
| Controller | Inherited movement rules, private visual associations, a body-relative orientation estimate and one stored feeding place. This demonstration uses no neural checkpoint. |
| Energy | Capacity of 1 unit. Each active step costs 1/256. Each capture offers 0.25 units, capped by available capacity. |
| Starting profiles | U starts with 1 usable unit. Y starts with 0.75 usable units and 0.25 in a yolk pool that pays for 64 steps. |
| Memory update | A positive net energy gain stores the larva’s location. An animal at capacity can catch prey without updating that record. |
| Intervention | After step 26, copy only the donor’s two stored coordinates. Preserve the recipient’s timestamp, gain, other memories, body, energy, prey and random states. |
| Return command | Turn up to 20° toward the stored place. Within 0.5 body lengths, request +20°. Request a forward movement of 0.2 body lengths. |
| Endpoint | Stop at exhaustion or after 1,024 steps. The replay freezes a panel when the larva exhausts its reserve. |
| Implementation | Static HTML, CSS, JavaScript and Canvas. The simulation and the verification tools use Python. |

## Results for E14

Both original larvae caught prey at steps 13 and 26. Y had already filled its usable reserve and its yolk covered maintenance. The second catch left Y’s first place intact. U gained energy and stored the second location. Each row below follows one recipient with its original record or a single coordinate substitution.

| Recipient | Location at step 26 | Turn at 27 | Next catch | Total captures | Outcome |
| --- | --- | ---: | ---: | ---: | --- |
| U · Energy up front | Own, second catch | +20° | 39 | 7 | Exhausted at 398 |
| U · Energy up front | From Y, first catch | −20° | 42 | 41 | Alive at 1,024 |
| Y · With yolk | Own, first catch | −20° | 42 | 36 | Alive at 1,024 |
| Y · With yolk | From U, second catch | +20° | 39 | 39 | Alive at 1,024 |

## What runs here?

The browser replays four recorded trajectories from Seed Model v0.5. Each pair compares one recipient with a copy of itself. The interactive turn calculation implements the selected return rule in JavaScript, with coordinates expressed in the arena frame. It computes one command only. The organism’s full Python simulation and all subsequent interactions are available on GitHub.

The deployed page is self-contained. It requires no model download, API key, server-side inference or GPU. It uses the v0.5 replay data format. Positions and heading in the replay are rounded for display. The live calculation uses the original pose at step 26. Food markers show prey offered during each step.

## How far does the finding go?

This is a post hoc analysis of EXP-003. Among 128 matched Y/U comparisons, 115 had identical paths and actions. Of the 13 with different commands, 11 first diverged when both animals were returning. We copied the coordinates in each direction in those 11 pairs. All 22 interventions reproduced the donor’s next command and pose. Only one changed survival.

The two directions share a history and some cases recur at multiple food delays. These selected comparisons demonstrate a mechanism in a simulation. They do not estimate a general survival benefit or validate a biological model of animal cognition. Use the Space for teaching, inspection and hypothesis generation.

A [follow-up comparison](https://huggingface.co/datasets/MrPatoVera/seed-model-foraging/blob/main/analysis/README.md) tracked agreement with the original donor after the transfer. In 10 of 22 directions the command, pose and captured prey IDs matched through the end. The other 12 matched for 10 to 52 steps before the first difference. This comparison measures agreement with the donor. A separate comparison with the recipient’s original life measures the effect of changing the location.

## Verification and resource use

The [turn verifier](https://huggingface.co/spaces/MrPatoVera/seed-model/blob/main/verify_turn.py) reads the live JavaScript rule from this Space and compares it with the [Python reference](https://github.com/patriciomvera/seed-model/blob/e0b3229e041b99d587a05aeb7ba6fda62f9a1a98/v0_4/reference/spatial_memory.py). It checks both the arrival decision and the requested turn at the step 26 pose.

| Positions tested | Count |
| --- | ---: |
| Original 121 × 101 grid and three additional probes | 12,224 |
| Three circles with radii 0.4999999, 0.5 and 0.5000001 | 2,160 |
| Uniform positions with seed 20261214 | 20,000 |
| **Total comparisons** | **34,384** |

The first release passed the original grid but disagreed with Python on four of 720 positions constructed at radius 0.5. The browser now handles rounding at the threshold explicitly. All 34,384 arrival decisions agreed and all turns matched within 0.000001°. The four recorded lives come from the original Python data and remain unchanged.

**What does a life cost to simulate?** In three local Linux processes, the original E14 Y simulation took 1.07–1.21 seconds per 1,024-step run. Peak process memory was approximately 83 MiB here. A second Linux environment reported 107–110 MiB with Python 3.12.16. These are observations on two systems. Library builds, the interpreter and the operating system can affect peak resident memory.

The timer covers the simulation loop after imports. On Linux the benchmark reads the process high-water mark from `ru_maxrss` and converts KiB to MiB before reading the archived trace. The figure includes the interpreter and imported libraries. Browser playback has a separate memory footprint.

### Reproduce from source

For the measured environment use Linux, Python 3.12.16, NumPy 2.3.5 and SciPy 1.17.0. Run in a fresh environment. The example uses sibling directories for convenience. The scripts accept any path to a source checkout. Node.js 24 is used only for the JavaScript check. The [replay verifier](https://huggingface.co/spaces/MrPatoVera/seed-model/blob/main/verify_e14.py) runs only when explicitly invoked locally.

```sh
git clone --depth 1 https://huggingface.co/spaces/MrPatoVera/seed-model seed-space
git clone --filter=blob:none --sparse -c core.autocrlf=false https://github.com/patriciomvera/seed-model.git seed-source
git -C seed-source switch --detach e0b3229e041b99d587a05aeb7ba6fda62f9a1a98
git -C seed-source sparse-checkout set --no-cone '/LICENSE' '/v0_4/**/*.py' '/v0_4/**/config.json' '/v0_5/'
python -m pip install numpy==2.3.5 scipy==1.17.0
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -B seed-space/verify_e14.py seed-source --benchmark
python -B seed-space/verify_turn.py seed-source
cd seed-source
python -B -m v0_5.experiments.exp_003_yolk.verify
python -B -m v0_5.analyses.exp_003_memory.audit
```

The first script compares all four embedded replays with the archived trajectories and checks the live presets. The optional benchmark reconstructs the original Y life and compares every frame and the terminal signature. The turn verifier uses Node to execute the JavaScript in the local HTML. Use a trusted copy. The final two commands check the experiment files and reconstruct the 22 interventions. Different numerical environments can affect exact replay.

## Evidence

The replay uses the frozen records in GitHub revision `e0b3229`. The [runtime and verification source](https://github.com/patriciomvera/seed-model/tree/main/v0_5/demos/e14) is maintained on main. The downloadable model and tabular dataset use the same underlying experiment records from revision `da90af6`.

- [Seed Model repository](https://github.com/patriciomvera/seed-model) · [Timeline](https://github.com/patriciomvera/seed-model/blob/main/docs/PROJECT_TIMELINE.md) · [How to cite the software](https://github.com/patriciomvera/seed-model/blob/main/CITATION.cff)
- [Study and interpretation](https://github.com/patriciomvera/seed-model/blob/e0b3229e041b99d587a05aeb7ba6fda62f9a1a98/docs/v0_5/V05_OBS_001_MEMORY_AND_ACTION.md)
- [Original E14 records and interventions](https://github.com/patriciomvera/seed-model/tree/e0b3229e041b99d587a05aeb7ba6fda62f9a1a98/v0_5/experiments/exp_003_yolk/results)
- [All 22 comparisons](https://github.com/patriciomvera/seed-model/blob/e0b3229e041b99d587a05aeb7ba6fda62f9a1a98/v0_5/analyses/exp_003_memory/evidence/interventions.csv)
- [Return rule in Python](https://github.com/patriciomvera/seed-model/blob/e0b3229e041b99d587a05aeb7ba6fda62f9a1a98/v0_4/reference/spatial_memory.py)
