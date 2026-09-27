"""Assemble the fixed EXP-006 evaluation payload from validated checkpoints."""
from __future__ import annotations

import gzip
import hashlib
import json
import platform
from pathlib import Path

import run

HERE = Path(__file__).resolve().parent


def collect() -> dict:
    config = run.cfg()
    manifest = json.loads((HERE / "evaluation_manifest.json").read_text(encoding="utf-8"))
    identity = run.identity(config, manifest)
    root = HERE / "results" / "evaluation_attempts" / identity / "checkpoints"
    records = []
    for case in manifest["cases"]:
        for condition in manifest["conditions"]:
            for arm in manifest["arms"]:
                name = f'{case["case_id"]}_{condition}_{arm}.json'
                path = root / name
                if not path.is_file():
                    raise RuntimeError(f"missing checkpoint: {name}")
                required = {"experiment_id": "EXP-006", "mode": "evaluation",
                            "case_id": case["case_id"], "condition": condition,
                            "arm": arm, "horizon": manifest["horizon"],
                            "input_identity": identity, "config_hash": run.sha(config),
                            "manifest_hash": manifest["manifest_hash"]}
                try:
                    saved = json.loads(path.read_text(encoding="utf-8"))
                    record = run.validate_checkpoint(saved, required)
                except Exception as exc:
                    raise RuntimeError(f"unreadable checkpoint: {name}: {exc}") from exc
                records.append({**record, "reflection": case["reflection"]})
    if len(records) != 512 or len({(r["case_id"], r["condition"], r["arm"]) for r in records}) != 512:
        raise RuntimeError("expected exactly 512 unique evaluation cells")
    return {"experiment_id": "EXP-006", "input_identity": identity,
            "config_hash": run.sha(config), "manifest_hash": manifest["manifest_hash"],
            "horizon": manifest["horizon"], "records": records,
            "execution_metadata": {"collector": "collect.py", "collector_python": platform.python_version(),
                                   "checkpoint_root": str(root.relative_to(HERE)),
                                   "checkpoint_count": len(records),
                                   "unique_cell_count": len({(r["case_id"], r["condition"], r["arm"]) for r in records}),
                                   "checkpoint_environments": sorted({json.dumps(json.loads((root / f'{r["case_id"]}_{r["condition"]}_{r["arm"]}.json').read_text(encoding="utf-8"))["provenance"]["environment"], sort_keys=True) for r in records}),
                                   "source_files": {name: hashlib.sha256((HERE / name).read_bytes()).hexdigest() for name in ("config.json", "evaluation_manifest.json", "run.py", "manifest_tool.py")}}}


def main() -> None:
    payload = collect()
    target = HERE / "results" / "evaluation.json.gz"
    with gzip.open(target, "wt", encoding="utf-8", newline="\n") as output:
        json.dump(payload, output, separators=(",", ":"))
    print(f"assembled {payload['execution_metadata']['unique_cell_count']} unique cells: {target}")


if __name__ == "__main__":
    main()
