"""Read-only verification of the package or comparison with a fresh run."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
from .simulate import HERE, prev

previous = prev.previous


def verify(repeat=None):
    lines = (HERE/"SHA256SUMS").read_text().splitlines()
    for item in lines:
        digest, path = item.split("  ", 1)
        if hashlib.sha256((HERE/path).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Package digest differs for {path}")
    source = HERE/"results"
    design = json.loads((source/"design.json").read_bytes())
    for path, expected in design["parent_inputs"]["sources"].items():
        if previous.sha(previous.ROOT / path) != expected:
            raise ValueError(f"Parent digest differs for {path}")
    if previous.sha(Path(previous.__file__)) != design["parent_inputs"]["simulation_sha256"]:
        raise ValueError("EXP-002 simulation code differs")
    for path, expected in design["sources"].items():
        if previous.sha(previous.ROOT / path) != expected:
            raise ValueError(f"Experimental source differs for {path}")
    if previous.sha(previous.HERE / "PROTOCOL.md") != design["parent_inputs"]["protocol_sha256"]:
        raise ValueError("EXP-002 protocol differs")
    if prev.pilot.digest(previous.FREEZE) != design["parent_inputs"]["freeze"]:
        raise ValueError("Pilot inputs differ")
    print(f"Checked {len(lines)} files and inherited source hashes.")
    if repeat is None:
        return
    for file in sorted(source.rglob("*")):
        if file.is_dir() or file.name == "design.json":
            continue
        other = repeat/file.relative_to(source)
        a, b = file.read_bytes(), other.read_bytes()
        if file.suffix == ".gz":
            a, b = gzip.decompress(a), gzip.decompress(b)
        if a != b:
            raise ValueError(f"Repeat differs for {other}")
    repeat_design = json.loads((repeat/"design.json").read_bytes())
    for field in ["sources", "cases", "config", "protocol_revision"]:
        if design[field] != repeat_design[field]:
            raise ValueError(f"Repeat design differs for {field}")
    print("All raw lives, reciprocal interventions, digests, analyses and playback match.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--repeat", type=Path)
    verify(parser.parse_args().repeat)
