# Reproducing Seed Model

[Try E14 in your browser](https://huggingface.co/spaces/MrPatoVera/seed-model) · [Space source](../v0_5/demos/e14/README.md) · [Study](v0_5/V05_OBS_001_MEMORY_AND_ACTION.md)

The Space plays four recorded lives and calculates one new turn on request. To inspect it without a checkout, download the [standalone HTML](https://huggingface.co/spaces/MrPatoVera/seed-model/resolve/main/index.html?download=true). For local scientific checks, use a clean Python 3.12 environment. The original numerical environment used Linux, Python 3.12.16, NumPy 2.3.5 and SciPy 1.17.0. Git should preserve line endings for hash checks.

## A small checkout for E14

```sh
git clone --depth 1 --filter=blob:none --sparse -c core.autocrlf=false https://github.com/patriciomvera/seed-model.git
cd seed-model
git sparse-checkout set --no-cone '/LICENSE' '/requirements-repro.txt' '/v0_4/**/*.py' '/v0_4/**/config.json' '/v0_5/'
python -m pip install -r requirements-repro.txt
python -B -m v0_5.experiments.exp_003_yolk.verify
python -B -m v0_5.analyses.exp_003_memory.audit
```

The first check validates 43 archived files and inherited source hashes. The audit reconstructs the selected return pairs and both transfer directions. Its expected record is 128 matched comparisons, 11 selected pairs, 22 matching next commands and poses, and one survival change. The analysis uses a temporary directory. The [full experiment guide](../v0_5/experiments/exp_003_yolk/README.md) includes PowerShell commands.

## Public replay and evidence checks

With [the same numerical dependencies](../requirements-repro.txt), install pytest 8.4.2 and make Node.js 24 available on the path. The browser test executes the JavaScript return rule with Node. It does not require an npm install. From the repository root run

```sh
python -m pip install pytest==8.4.2
python -B -m pytest -q v0_5/tests
python -B -m v0_5.experiments.exp_004_crossed_lines.verify
python -B v0_5/analyses/obstacle_transfer/verify.py
```

[How to rebuild the HTML](../v0_5/demos/e14/README.md) explains the boundary checks. [The obstacle study](../v0_5/analyses/obstacle_transfer/README.md) explains which comparisons were planned locally and which followed inspection.

## Historical suites and documentation

Some historical tests compare files against older commits with Git. Use a full checkout for these suites. For large files the initial download can take time. To expand the shallow checkout above, run `git sparse-checkout disable` and `git fetch --unshallow origin`. These commands are only needed for a sparse and shallow clone, respectively.

The [historical dependencies](../requirements-v01.txt) include Transformers for the v0.4 processor check. Pytest 8.4.2 retains compatibility with the original nested comparisons. The following example uses CPU PyTorch on Linux.

```sh
python -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.9.1
python -m pip install -r requirements-v01.txt
python -B scripts/check_docs.py
python -B -m pytest -q v0_4/tests
cd experiment
python -B -m pytest -q tests
```

The v0.1 test suite reads the [archived v0.1 README](HISTORY_V0_1.md) for its scientific claims. The [current project overview](../README.md) covers the latest studies. The [historical notebook](../notebooks/swm_online_random_walk_bridge_v1_colab.ipynb) is also linked from its old documentation location to preserve the original prompts.

In v0.4, a checkpoint generated on another platform can differ at the last digit of a polygon distance. The historical contact test checks the archived file hash and compares behavior, contact decisions, energy and random streams with a fresh run. The separate reuse test creates a local checkpoint, validates it twice, verifies unchanged bytes and rejects altered latch counts. The original validator and the archived measurements retain their exact hashes. A successful comparison of behavior does not imply identical floating-point state across platforms.

## Project layout

| Area | Purpose |
| --- | --- |
| [docs](README.md) | Research framing, preregistration, decisions, milestones and version guides |
| [experiment](../experiment) | Original v0.1 prediction work |
| [v0.2](../v0_2/README.md) and [v0.3](../v0_3/README.md) | Binocular sensing, energy and food memory |
| [v0.4](v0_4/README.md) | Shared worlds, contact and conditioned behavior |
| [v0.5](v0_5/README.md) | Experimental lives, interventions and public replay |
| [notebooks](../notebooks), [scripts](../scripts) and [web](../web) | Historical runners, repository utilities and the earlier web viewer |
