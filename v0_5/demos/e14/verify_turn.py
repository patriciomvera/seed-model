"""Compare the actual browser return rule in a trusted E14 build with Python."""
import argparse
import json
import math
from pathlib import Path
import random
import subprocess
import sys

HERE = Path(__file__).resolve().parent
TOLERANCE_DEG = 1e-6
SEED = 20261214


def cases(x, y):
    grid = [(i / 10, j / 10) for i in range(121) for j in range(101)]
    yield "original grid and three probes", grid + [(x, y), (x + 0.5, y), (x, y + 0.5)]
    for radius in [0.4999999, 0.5, 0.5000001]:
        yield f"radius {radius}", [
            (x + radius * math.cos(math.tau * i / 720),
             y + radius * math.sin(math.tau * i / 720))
            for i in range(720)
        ]
    rng = random.Random(SEED)
    yield f"uniform sample, seed {SEED}", [(rng.uniform(0, 12), rng.uniform(0, 10))
                                            for _ in range(20_000)]


def compare(page, source):
    sys.path.insert(0, str(source.resolve()))
    from v0_4.reference.orientation import OrientationState
    from v0_4.reference.spatial_memory import FoodPlaceAnchor, directed_action

    data, _ = json.JSONDecoder().raw_decode(page.split("const DATA=", 1)[1])
    x, y, heading = data["f26"]
    state = OrientationState(x, y, heading)
    groups = list(cases(x, y))
    points = [point for _, group in groups for point in group]
    # Run the deployed JS functions themselves, outside the DOM, using Node.
    rule = page.split("// BEGIN RETURN RULE", 1)[1].split("// END RETURN RULE", 1)[0]
    script = """
const {pose,points} = JSON.parse(require("node:fs").readFileSync(0, "utf8"));
const [bx,by,ba] = pose, tau=2*Math.PI, rad=Math.PI/180;
""" + rule + """
process.stdout.write(JSON.stringify(points.map(([x,y]) => [turn(x,y),arrived(x-bx,y-by)])));
"""
    result = subprocess.run(["node", "-e", script], check=True, capture_output=True,
                            input=json.dumps(dict(pose=data["f26"], points=points)), text=True)
    output = json.loads(result.stdout)
    if len(output) != len(points):
        raise RuntimeError("Incomplete JavaScript results")
    js_rows = iter(output)
    tested = 0
    for label, group in groups:
        errors = []
        for a, b in group:
            angle, inside = next(js_rows)
            action, expected = directed_action(FoodPlaceAnchor(a, b, .1, 26), state)
            delta = abs(angle - math.degrees(action[0]))
            if inside != expected or not math.isfinite(delta) or delta > TOLERANCE_DEG:
                raise RuntimeError(f"{label} at {(a,b)}: JS {(angle,inside)}, "
                                   f"Python {(math.degrees(action[0]),expected)}")
            errors.append(delta)
        tested += len(group)
        print(f"{label} | {len(group)} matches | maximum error {max(errors):.3g} degrees")
    return tested


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Seed Model repository root")
    args = parser.parse_args()
    n = compare((HERE / "index.html").read_text(encoding="utf-8"), args.source)
    print(f"Verified {n:,} arrival decisions and turns.")
