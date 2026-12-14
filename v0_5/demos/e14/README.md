# E14 · Browser demonstration

[Open Seed Model](https://huggingface.co/spaces/MrPatoVera/seed-model) · [Study](../../../docs/v0_5/V05_OBS_001_MEMORY_AND_ACTION.md) · [Space card](SPACE.md)

The [page template](template.html) contains the renderer and return calculation. The [builder](build.py) reads two archived E14 lives and the two coordinate-only interventions. It writes a single HTML file that works offline. The browser computes one turn for any point selected in the lower panel. The recorded continuations above it stay fixed.

## Build and check

Use Python 3.12 and Node.js 24 from the repository root. These commands create a local copy and verify its contents. No credentials or external service are needed once dependencies are installed.

```sh
python -m pip install -r requirements-repro.txt
python -B v0_5/demos/e14/build.py v0_5/demos/e14/index.html
python -B v0_5/demos/e14/verify_e14.py .
python -B v0_5/demos/e14/verify_turn.py .
```

The Space includes the generated HTML, both verifiers, [SPACE.md](SPACE.md) as its README, the [project license](../../../LICENSE) and a [technical sheet](https://huggingface.co/spaces/MrPatoVera/seed-model/resolve/main/Seed-Model-Technical-Sheet.pdf). The verifiers read the HTML next to the script. Run the turn check only on a trusted build, as Node executes its embedded JavaScript rule.

## The half-body-length boundary

The Python controller treats a rounded distance of 0.5 as arrival and requests +20°. A one-unit difference in the last binary digit can produce an opposite turn. The earlier browser implementation disagreed in four of 720 positions constructed at radius 0.5. The replays did not use that calculation.

The browser now checks the exact sum of the squared binary64 displacements near the threshold. It compares that sum with the squared midpoint between 0.5 and the next representable distance. A tie rounds to 0.5. Squaring the rounded inputs and comparing directly to 0.25 would move the cutoff.

The [turn check](verify_turn.py) tests 12,221 grid points plus three probes, 720 points on each of three circles and 20,000 reproducible random positions. Both arrival decisions and requested turns must match the Python rule, with a maximum allowed angular difference of 0.000001°. This is a finite regression check at the recorded pose.
